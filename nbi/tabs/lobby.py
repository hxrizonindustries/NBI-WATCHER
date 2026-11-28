from datetime import datetime, timedelta, timezone

from PySide6.QtCore import QDate, QLocale, Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..core import market
from ..core.asyncutil import run_async
from ..i18n import get_language, tr
from ..theme import DANGER, OK
from ..widgets import Led

_LOCALES = {"es": QLocale.Language.Spanish, "en": QLocale.Language.English, "fr": QLocale.Language.French}
_DATE_FMT = {"es": "dddd, d 'de' MMMM 'de' yyyy", "en": "dddd, d MMMM yyyy", "fr": "dddd d MMMM yyyy"}


class ClockCard(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        self.caption = QLabel()
        self.caption.setObjectName("tint")
        self.time = QLabel("--:--:--")
        self.time.setObjectName("clock")
        self.date = QLabel()
        self.date.setObjectName("muted")
        for w in (self.caption, self.time, self.date):
            lay.addWidget(w)


class LobbyTab(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.server = None          # last status dict, or None when unreachable
        self.server_known = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(12)
        self.h1 = QLabel()
        self.h1.setObjectName("h1")
        lay.addWidget(self.h1)

        row = QHBoxLayout()
        self.local = ClockCard()
        self.eve = ClockCard()
        row.addWidget(self.local)
        row.addWidget(self.eve)
        lay.addLayout(row)

        card = QFrame()
        card.setObjectName("card")
        cl = QHBoxLayout(card)
        cl.setContentsMargins(18, 12, 18, 12)
        self.led = Led()
        self.srv_label = QLabel()
        self.srv_label.setObjectName("tint")
        self.srv_text = QLabel()
        self.dt_label = QLabel()
        self.dt_label.setObjectName("mono")
        cl.addWidget(self.led)
        cl.addWidget(self.srv_label)
        cl.addWidget(self.srv_text, 1)
        cl.addWidget(self.dt_label)
        lay.addWidget(card)

        self.summary = QLabel()
        self.summary.setObjectName("muted")
        lay.addWidget(self.summary)
        lay.addStretch(1)

        self.clock = QTimer(self)
        self.clock.timeout.connect(self._tick)
        self.clock.start(500)
        self.poll = QTimer(self)
        self.poll.timeout.connect(self._poll)
        self.poll.start(60_000)
        QTimer.singleShot(500, self._poll)
        self._tick()

    def retranslate(self):
        self.h1.setText(tr("lobby_title"))
        self.local.caption.setText(tr("lobby_local"))
        self.eve.caption.setText(tr("lobby_eve"))
        self.srv_label.setText(tr("lobby_server"))
        self._render_server()
        self._tick()

    def _poll(self):
        def done(r, e):
            self.server, self.server_known = (None if e else r), True
            self._render_server()
        run_async(market.server_status, done)

    def _render_server(self):
        if not self.server_known:
            self.led.set_color("#9d8aa8")
            self.srv_text.setText(tr("lobby_checking"))
        elif self.server:
            self.led.set_color(OK)
            self.srv_text.setText(tr("lobby_online", n=f"{self.server.get('players', 0):,}"))
        else:
            self.led.set_color(DANGER)
            self.srv_text.setText(tr("lobby_offline"))

    def _tick(self):
        loc = QLocale(_LOCALES.get(get_language(), QLocale.Language.English))
        now_l = datetime.now()
        now_u = datetime.now(timezone.utc)
        for card, n in ((self.local, now_l), (self.eve, now_u)):
            card.time.setText(n.strftime("%H:%M:%S"))
            card.date.setText(loc.toString(QDate(n.year, n.month, n.day), _DATE_FMT.get(get_language(), "dddd, d MMMM yyyy")).capitalize())
        dt = now_u.replace(hour=11, minute=0, second=0, microsecond=0)      # daily downtime 11:00 EVE time
        if dt <= now_u:
            dt += timedelta(days=1)
        left = int((dt - now_u).total_seconds())
        self.dt_label.setText(tr("lobby_downtime", t=f"{left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"))
        sh = self.shell
        try:
            self.summary.setText(tr("lobby_summary",
                                    m=tr("running") if sh.scanner.is_running() else tr("idle"),
                                    t=sh.tasks.open_count(), r=sh.timers.running_count()))
        except AttributeError:
            pass
