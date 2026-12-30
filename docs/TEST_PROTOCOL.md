# Протокол перевірки на Panasonic TX-P50ST30E

1. Телевізор і ПК підключити до однієї звичайної домашньої LAN. Не використовувати ізольований IPTV-порт роутера для локального DLNA.
2. Перевірити Nastavení sítě → Test připojení; записати факт отримання IP (не публікувати IP, MAC чи серійний номер).
3. Розпакувати тестові кліпи на USB і спробувати відтворити їх через штатний медіаплеєр.
4. Запустити dlna_lab.py за README; дозволити TCP 8200 і UDP 1900 лише в приватній мережі. Відкрити Media Server на ТВ.
5. Якщо сервер не видно: переконатися, що адреса ПК правильна; мережі не ізольовані; перевірити /device.xml на ПК; потім перевірити відомий DLNA-сервер як контроль. Не змінювати прошивку.

| Clip | USB: listed / video / sound | LAN: listed / video / sound | Notes |
|---|---|---|---|
| 01 H264/AAC MP4 | pending | pending | |
| 02 H264/AAC TS | pending | pending | |
| 03 MPEG2/MP2 TS | pending | pending | |
| 04 H264/AC3 TS | pending | pending | |

Pass: video and tone play for full 8 seconds; report error text if failure. A failed container test does not alone identify which codec is unsupported. Real live streams are a subsequent test, not part of this phase.
