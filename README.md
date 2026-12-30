# VIERA Revival

Дослідницький проєкт модернізації Panasonic VIERA TX-P50ST30E (2011). Мета — локальне мережеве відтворення, доступ до дозволених IPTV-джерел, дослідження штатного ПЗ та відновлення функцій Smart TV без пошкодження телевізора.

**Статус:** лабораторний прототип, не прошивка. Апаратну підтримку DVB-T2 та HEVC не доведено. Не встановлювати ST30B-прошивку на ST30E.

## Швидкий старт (Windows / Linux)

Python 3.10+; для генерації кліпів потрібні FFmpeg і ffprobe в PATH. Сервер не потребує сторонніх Python-бібліотек.

```powershell
python -m unittest discover -s tests -v
python tools/make_media.py media
ipconfig
python tools/dlna_lab.py --ip 192.168.1.100 --media media
```

Заміни IP на адресу комп'ютера, не телевізора. На Linux: `ip -4 addr`. Обидва пристрої мають бути в одній локальній мережі. Дозволити Python лише у приватній мережі; не відкривати порти на інтернет. На телевізорі: VIERA TOOLS → Media Server / Mediální server → VIERA Revival Lab. Тестова сторінка: `http://IP_ПК:8200/device.xml`.

## Документація

- [Roadmap](docs/ROADMAP.md)
- [Протокол перевірки](docs/TEST_PROTOCOL.md)
- [Phase 2](docs/PHASE2_REPORT.md) · [Phase 3](docs/PHASE3_REPORT.md) · [Phase 4](docs/PHASE4_REPORT.md)
- [Правила для агентів](AGENTS.md)
- [Статус імпорту](docs/IMPORT_NOTES.md)

Це мінімальний прототип: GENA/event subscription, повна DLNA-сертифікація, реальний multicast-тест на домашній мережі та сумісність з Panasonic ще не перевірені. Нульове виявлення не доводить несправність ТВ.

Оригінальні прошивки, розпаковані системні файли, ключі та персональні мережеві дані не публікуються. Ліцензію власного коду ще не обрано.
