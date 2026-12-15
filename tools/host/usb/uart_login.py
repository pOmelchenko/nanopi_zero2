"""Вход в уже загруженную NanoPi Zero2 через UART на 9600 бод (macOS, pySerial 3.5)."""
import argparse
import re
import sys
import time
from pathlib import Path

import serial
from serial.tools.miniterm import Miniterm


def wait_for_login(port):
    """Отправить один Enter, если порт молчит. Не отправлять учётные данные."""
    prompt = re.compile(rb'(?:^|\n)nanopi-zero2 login: *$')
    time.sleep(0.25)
    data = port.read(256)
    if not data:
        port.write(b'\r')
        port.flush()
    deadline = time.monotonic() + 7
    while time.monotonic() < deadline:
        if prompt.search(data):
            return
        data = (data + port.read(256))[-2048:]
    raise SystemExit('Нет приглашения nanopi-zero2 login: на скорости 9600. Проверьте порт и состояние входа.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port', type=Path, help='Путь к порту выбранного USB–UART на Mac')
    parser.add_argument('--check', action='store_true', help='Только проверить наличие приглашения')
    options = parser.parse_args()
    if not str(options.port).startswith('/dev/cu.') or not options.port.is_char_device():
        parser.error('Укажите символьное устройство /dev/cu.… для адаптера NanoPi.')
    if not options.check and not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error('Для входа нужен интерактивный терминал.')
    with serial.Serial(str(options.port), 9600, timeout=0.15, write_timeout=2, exclusive=True) as port:
        print('Дождитесь запроса имени пользователя.', flush=True)
        wait_for_login(port)
        if options.check:
            print('Приглашение NanoPi получено на 9600 бод.')
            return
        print('Для выхода из Linux введите exit, затем нажмите Ctrl+] для закрытия порта.')
        terminal = Miniterm(port, echo=False, eol='cr')
        terminal.raw = True
        terminal.set_rx_encoding('UTF-8')
        terminal.set_tx_encoding('UTF-8')
        terminal.start()
        try:
            print('nanopi-zero2 login: ', end='', flush=True)
            terminal.join(True)
        finally:
            terminal.stop()
            terminal.join()
            terminal.console.cleanup()
    print('\nПорт на Mac освобождён.')


if __name__ == '__main__':
    main()
