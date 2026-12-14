"""Guard the NanoPi Zero2 SPI1 installer. Only the recorded Ubuntu #27 images."""

import argparse
import base64
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


SYS, PROC, DEV, ETC = map(Path, ("/sys", "/proc", "/dev", "/etc"))
MODULE = ETC / "modules-load.d/nanopi-xpt2046.conf"
SIZE = 16 * 1024 * 1024
STOCK = "553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297"
DISPLAY = "0fa020c4b3d754efd39ad543dbf43a6a1c5cd9eb719408c65faf03caae021df1"
TOUCH = "4c34f6602fa120ad5599e6502348b62cd3a444bc832cf37a13590fc6f86543c4"
MEDIA = {"emmc": ("mmcblk2", "MMC", "ffbf0000.mmc"),
         "sd": ("mmcblk0", "SD", "ffc30000.mmc")}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def board():
    dt = PROC / "device-tree"
    check((dt / "model").read_bytes() == b"FriendlyElec NanoPi Zero2\0" and
          b"friendlyelec,nanopi-zero2" in (dt / "compatible").read_bytes().split(b"\0")
          and "NanoPi-Zero2" in (ETC / "friendlyelec-release").read_text(),
          "Нужна NanoPi Zero2 с FriendlyElec")
    kernel = os.uname()
    release = (ETC / "os-release").read_text().splitlines()
    check(kernel.release == "6.1.141" and kernel.version.startswith("#27 ")
          and "ID=ubuntu" in release and "VERSION_CODENAME=noble" in release,
          "Нужна FriendlyElec Ubuntu Noble 6.1.141 #27. Для #61 см. docs/guides/peripherals/friendlyelec.md")
    spi = dt / "spi@ff9d0000"
    status = (spi / "status").read_bytes()
    check(status in (b"disabled\0", b"okay\0"), "Неизвестный статус SPI1")
    if status == b"disabled\0":
        return STOCK
    return TOUCH if (spi / "touchscreen@1").is_dir() else DISPLAY


def inventory():
    fields = "NAME,TYPE,PKNAME,PARTLABEL,RO,SIZE,MOUNTPOINTS"
    output = subprocess.check_output(["lsblk", "-blJ", "-o", fields])
    return json.loads(output)["blockdevices"]


def identify(media):
    args = (PROC / "cmdline").read_text().split()

    def parameter(key):
        values = [word.split("=", 1)[1] for word in args if word.startswith(key + "=")]
        check(len(values) == 1, f"Неоднозначный параметр загрузки {key}")
        return values[0]

    boot = parameter("storagemedia")
    check(boot in MEDIA and media in ("auto", boot), "Не совпадает носитель загрузки")
    name, kind, controller = MEDIA[boot]
    root, data = name + "p8", name + "p9"
    check(parameter("root") == "/dev/" + root and parameter("data") == "/dev/" + data,
          "Корень и userdata должны принадлежать загрузочному носителю")
    if any(arg.startswith("androidboot.storagemedia=") for arg in args):
        check(parameter("androidboot.storagemedia") == boot, "Разные носители в cmdline")
    active = {p.name for p in (SYS / "fs/ext4").glob("mmcblk*p[89]") if p.is_dir()}
    check(active == {root, data}, "Неоднозначные активные разделы ext4 p8/p9")
    disk = SYS / "block" / name
    check(controller in disk.resolve(strict=True).parts and
          (disk / "device/type").read_text().strip() == kind, "Не тот контроллер или тип MMC")
    cid = (disk / "device/cid").read_text().strip()
    check(re.fullmatch("[0-9a-fA-F]{32}", cid) and int(cid, 16), "Нет идентификатора носителя")
    part = disk / (name + "p4")
    targets = [p for p in inventory() if p["partlabel"] == "resource"]
    check(len(targets) == 1, "Нужен ровно один раздел resource")
    target = targets[0]
    check(target["name"] == part.name and target["type"] == "part" and
          target["pkname"] == name and target["size"] == SIZE and target["ro"] is False,
          "Неверная цель, размер или режим resource")
    check((part / "partition").read_text().strip() == "4" and
          (part / "start").read_text().strip() == "40960" and
          (part / "size").read_text().strip() == "32768", "Границы resource изменились")
    number = (part / "dev").read_text().strip()
    devno = os.makedev(*map(int, number.split(":")))
    mounts = (PROC / "self/mountinfo").read_text().splitlines()
    roots = [line for line in mounts if line.split()[4] == "/"]
    check(len(roots) == 1 and (f" - ext4 /dev/{root} " in roots[0] or
          (" - overlay " in roots[0] and "upperdir=/data/root" in roots[0].split()[-1].split(","))),
          "Корень не соответствует схеме загрузки FriendlyElec")
    check(not any(target["mountpoints"]) and not any((part / "holders").iterdir()) and
          all(line.split()[2] != number for line in mounts),
          "Раздел resource занят")
    for line in (PROC / "swaps").read_text().splitlines()[1:]:
        check(os.stat(line.split()[0]).st_rdev != devno, "Раздел используется для подкачки")
    sequence = int((disk / "diskseq").read_text())
    check(sequence > 0, "Нет номера подключения диска")
    return {"name": part.name, "dev": devno, "card": digest(cid.encode()), "sequence": sequence}


@contextlib.contextmanager
def device(target, writable=False):
    flags = os.O_RDWR if writable else os.O_RDONLY
    fd = os.open(DEV / target["name"], flags | os.O_EXCL | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        check(stat.S_ISBLK(info.st_mode) and info.st_rdev == target["dev"]
              and os.lseek(fd, 0, os.SEEK_END) == SIZE, "Подмена раздела или неверный размер")
        yield fd
    finally:
        os.close(fd)


def read_image(fd):
    image = os.pread(fd, SIZE, 0)
    check(len(image) == SIZE, "Неполное чтение resource")
    return image


def write_image(fd, image):
    check(len(image) == SIZE, "Неверный размер образа")
    step = 1024 * 1024
    for start in range(0, SIZE, step):
        check(os.pwrite(fd, image[start:start + step], start) == step, "Неполная запись resource")
    os.fsync(fd)
    fcntl.ioctl(fd, 0x1261)  # BLKFLSBUF, then read the entire partition.
    check(read_image(fd) == image, "Содержимое resource после записи не совпало")


def module_state():
    try:
        info = MODULE.lstat()
    except FileNotFoundError:
        return None
    check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Автозагрузка должна быть обычным файлом")
    return {"content": base64.b64encode(MODULE.read_bytes()).decode(),
            "mode": stat.S_IMODE(info.st_mode), "uid": info.st_uid, "gid": info.st_gid}


def with_touch(state):
    result = state.copy() if state else {
        "content": "", "mode": 0o644, "uid": os.geteuid(), "gid": os.getegid()
    }
    data = base64.b64decode(result["content"])
    if not any(line.strip() == b"ads7846" for line in data.splitlines()):
        if data and not data.endswith(b"\n"):
            data += b"\n"
        result["content"] = base64.b64encode(data + b"ads7846\n").decode()
    return result


def update_module(before, after):
    check(module_state() == before, "Файл автозагрузки изменился")
    if before == after:
        return
    if after is None:
        MODULE.unlink()
    else:
        with tempfile.NamedTemporaryFile(dir=MODULE.parent, delete=False) as tmp:
            path = Path(tmp.name)
            try:
                tmp.write(base64.b64decode(after["content"], validate=True))
                tmp.flush()
                owner = after["uid"], after["gid"]
                info = os.fstat(tmp.fileno())
                if owner != (info.st_uid, info.st_gid):
                    os.fchown(tmp.fileno(), *owner)
                os.fchmod(tmp.fileno(), after["mode"])
                os.fsync(tmp.fileno())
                os.replace(path, MODULE)
            finally:
                path.unlink(missing_ok=True)
    check(module_state() == after, "Не удалось сверить автозагрузку")


def secure_dir(path, create=True):
    check(path.is_absolute() and ".." not in path.parts, "Нужен абсолютный путь без ..")
    for folder in (*reversed(path.parents), path):
        if create and folder == path:
            folder.mkdir(mode=0o700, exist_ok=True)
        info = folder.lstat()
        check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
              f"Каталог должен принадлежать root и быть защищён от записи другими: {folder}")


def save_file(path, data):
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    check(path.read_bytes() == data, f"Не удалось сверить копию {path}")


def backup(folder, target, original, wanted, before, after):
    directory = Path(tempfile.mkdtemp(prefix="spi-", dir=folder))
    state = {"name": target["name"], "card": target["card"], "old": digest(original),
             "new": digest(wanted), "before": before, "after": after}
    save_file(directory / "resource.img", original)
    raw = json.dumps(state).encode()
    save_file(directory / "state.json", raw)
    save_file(directory / "state.sha256", digest(raw).encode())
    os.sync()
    print(f"Копия: {directory}  SHA-256: {state['old']}", file=sys.stderr, flush=True)


def restore_plan(directory, target, current, module):
    secure_dir(directory, create=False)
    raw = (directory / "state.json").read_bytes()
    check(digest(raw) == (directory / "state.sha256").read_text(), "Повреждена опись копии")
    state = json.loads(raw)
    original = (directory / "resource.img").read_bytes()
    check(state["name"] == target["name"] and state["card"] == target["card"],
          "Копия от другого носителя")
    check(digest(original) == state["old"] in (STOCK, TOUCH) and len(original) == SIZE,
          "Неверная копия resource")
    check((state["old"], state["new"]) in ((STOCK, DISPLAY), (STOCK, TOUCH), (TOUCH, TOUCH))
          and digest(current) in (state["new"], state["old"]),
          "Текущий раздел не соответствует этой установке")
    check(state["after"] == (with_touch(state["before"]) if state["new"] == TOUCH else state["before"]),
          "Неверная запись автозагрузки в описи")
    check(module in (state["before"], state["after"]), "Автозагрузка изменена после установки")
    return original, state["before"]


def apply_change(args, target, current, wanted, before, after):
    if current == wanted and before == after:
        print("Изменения не нужны.", file=sys.stderr)
        return
    check(args.mode == "install", "Для изменения системы требуется --install")
    if before != after:
        check(stat.S_ISDIR(MODULE.parent.lstat().st_mode), "Нет каталога автозагрузки")
    if not args.rollback:
        backup(args.work / "backups", target, current, wanted, before, after)
    live = board()
    check(live == digest(current) or (args.rollback and live == digest(wanted)),
          "Загруженное дерево не соответствует установке")
    check(identify(args.media) == target, "Носитель изменился во время подготовки")
    with device(target, writable=current != wanted) as fd:
        check(read_image(fd) == current, "Исходный раздел изменился")
        check(module_state() == before, "Автозагрузка изменилась")
        check(identify(args.media) == target, "Носитель изменился перед записью")
        if current != wanted:
            write_image(fd, wanted)
        update_module(before, after)
        os.sync()
        check(read_image(fd) == wanted and module_state() == after and
              identify(args.media) == target, "Ошибка итоговой проверки")
    print("Сверены 16 МиБ resource и автозагрузка.", file=sys.stderr, flush=True)
    if args.reboot:
        subprocess.run(["systemctl", "reboot"], check=True)


def run(args):
    live = board()
    # A missing SPI driver is a reason to roll back a known image.
    if live != STOCK and not args.rollback:
        check((DEV / "spidev1.0").is_char_device(), "Нет spidev1.0")
    target = identify(args.media)
    with device(target) as fd:
        current = read_image(fd)
    actual = digest(current)
    check(actual in (STOCK, DISPLAY, TOUCH), "Неизвестный образ resource для #27")
    check(actual == live or args.rollback is not None, "Образ resource не совпал с загруженным деревом устройств")
    before = module_state()
    print(f"Проверено {target['name']}, 16 МиБ, SHA-256 {actual}", file=sys.stderr)
    if args.mode == "check":
        print("SPI1:", {STOCK: "выключена", DISPLAY: "дисплей", TOUCH: "дисплей и тачскрин"}[live],
              file=sys.stderr)
        print("Автозагрузка ads7846:", "есть" if with_touch(before) == before else "нет",
              file=sys.stderr)
        return
    if not args.rollback and live != STOCK:
        check(not args.touch or live == TOUCH, "Для смены режима сначала верните заводской resource")
        if args.mode == "build" or not args.touch or with_touch(before) == before:
            print("SPI1 уже включена. Изменения не нужны.", file=sys.stderr)
            return
    check(MODULE not in (args.work, *args.work.parents), "Недопустимый рабочий каталог")
    secure_dir(args.work)
    if args.mode == "install":
        secure_dir(args.work / "backups")
    if args.rollback:
        wanted, after = restore_plan(args.work / "backups" / args.rollback, target, current, before)
        apply_change(args, target, current, wanted, before, after)
        return
    after = with_touch(before) if args.touch else before
    if live != STOCK:
        apply_change(args, target, current, current, before, after)
        return

    runs = args.work / "runs"
    secure_dir(runs)
    run_dir = Path(tempfile.mkdtemp(prefix="run.", dir=runs))
    save_file(run_dir / "resource.img.original", current)
    image = run_dir / ("resource.img.spi-touch" if args.touch else "resource.img.spi")
    build(run_dir, args.touch)
    wanted = image.read_bytes()
    check(len(wanted) == SIZE and digest(wanted) == (TOUCH if args.touch else DISPLAY),
          "Сборка отличается от проверенного образа #27")
    check((run_dir / "resource.img.original").read_bytes() == current, "Исходная копия изменилась")
    if args.mode == "install":
        apply_change(args, target, current, wanted, before, after)


def build(run_dir, touch):
    builder = Path(__file__).with_name("enable_spi1.sh")
    subprocess.run(["bash", "-c", 'set -e; source "$1"; build_image "$2" "$3"',
                    "spi1", str(builder), str(run_dir), str(int(touch))], check=True)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="enable_spi1.sh", allow_abbrev=False,
        description="SPI1 для NanoPi Zero2, FriendlyElec Ubuntu 6.1.141 #27.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_const", dest="mode", const="check",
                      help="только чтение, режим по умолчанию")
    mode.add_argument("--build", action="store_const", dest="mode", const="build",
                      help="установить пакеты и собрать проверенный образ в рабочем каталоге")
    mode.add_argument("--install", action="store_const", dest="mode", const="install",
                      help="собрать и установить с резервной копией или выполнить откат")
    parser.set_defaults(mode="check")
    parser.add_argument("--media", choices=MEDIA, help="носитель работающей ОС, обязателен для установки")
    parser.add_argument("--touch", action="store_true", help="XPT2046 на CS1, подключите T_IRQ")
    parser.add_argument("--rollback", metavar="spi-ID", help="вернуть resource и автозагрузку из копии")
    parser.add_argument("--reboot", action="store_true", help="перезагрузить после сверки изменений")
    parser.add_argument("--work-dir", dest="work", type=Path, default=Path("/var/lib/nanopi-zero2-spi1"))
    args = parser.parse_args(argv)
    if args.mode == "install" and not args.media:
        parser.error("--install требует --media emmc или --media sd")
    if args.mode != "install" and (args.reboot or args.rollback is not None):
        parser.error("--reboot и --rollback требуют --install")
    if args.rollback is not None and (args.touch or not re.fullmatch(r"spi-[a-z0-9_]+", args.rollback)):
        parser.error("Для отката укажите имя каталога spi-ID без --touch")
    args.media = args.media or "auto"
    return args


if __name__ == "__main__":
    options = parse_args(sys.argv[1:])
    try:
        check(os.geteuid() == 0, "Запустите через sudo")
        os.umask(0o077)
        if options.mode == "check":
            run(options)
        else:
            with open("/run/nanopi-zero2-spi1.lock", "a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                run(options)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка: {error}. Не перезагружайте плату до проверки состояния.")
