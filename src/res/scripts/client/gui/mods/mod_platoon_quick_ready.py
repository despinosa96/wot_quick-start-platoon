# -*- coding: utf-8 -*-
"""Listo y batalla con el boton grande, para el jefe del peloton.

Yo no estoy listo, falta alguien por estarlo:  LISTO, solo me pone listo.
Yo no estoy listo, todos los demas si:         BATALLA, me pone listo y entra.
Yo ya estoy listo:                             el juego de siempre. Nunca entra solo, y si
                                               falta alguien pregunta antes de entrar.
Yo ya estoy listo y mantengo Ctrl:             NO LISTO, me quita el listo.
"""
import functools
import traceback

import BigWorld
import Keys

READY, BATTLE, UNREADY = 'ready', 'battle', 'unready'
STEP = 0.1              # cada cuanto se mira si el servidor ya me da por listo
LIMIT = 50              # intentos: cinco segundos
_errors = set()


def log(text):
    print '[platoon_quick_ready] %s' % text


def log_error():
    text = traceback.format_exc()
    if text not in _errors:
        _errors.add(text)
        log(text)


def ctrl_down():
    return bool(BigWorld.isKeyDown(Keys.KEY_LCONTROL) or BigWorld.isKeyDown(Keys.KEY_RCONTROL))


def others_in(entity):
    slots = entity.getSlotsIterator(*entity.getUnit(unitMgrID=entity.getID()))
    return [s.player for s in slots if s.player and not s.player.isCurrentPlayer()]


def roster(others):
    return set(p.dbID for p in others)


def all_ready(others):
    """Hay alguien mas en el peloton y todos estan listos."""
    return bool(others) and all(p.isReady and not p.isInArena() for p in others)


def can_unready(entity):
    from gui.prb_control.entities.base.squad.entity import SquadEntity
    return (isinstance(entity, SquadEntity) and entity.isCommander() and not entity.isInQueue()
            and entity.getPlayerInfo().isReady and bool(others_in(entity)))


def button_mode(entity):
    """READY, BATTLE, UNREADY o None, que deja el boton como lo tenga el juego."""
    from gui.prb_control.entities.base.squad.entity import SquadEntity
    from gui.prb_control.settings import UNIT_RESTRICTION
    if not isinstance(entity, SquadEntity) or not entity.isCommander():
        return None
    if entity.isInQueue():
        return None
    if entity.getPlayerInfo().isReady:
        return UNREADY if ctrl_down() and can_unready(entity) else None
    result = entity.canPlayerDoAction()
    # Solo se levanta este bloqueo, el de "ponte listo antes". Los demas son reales.
    if result.isValid or result.restriction != UNIT_RESTRICTION.COMMANDER_VEHICLE_NOT_SELECTED:
        return None
    others = others_in(entity)
    if not others:
        return None
    return BATTLE if all_ready(others) else READY


class Launch(object):
    """Entrada en batalla pedida con un clic: espera a que el servidor me de por listo.

    Si mientras tanto cambia quien esta en el peloton, o alguien deja de estar listo, no
    entra: hay que volver a pulsar.
    """

    def __init__(self):
        self.entity = self.start = self.mates = None
        self.left = 0

    def active(self):
        return self.entity is not None

    def begin(self, entity, mates, start):
        self.entity, self.mates, self.start, self.left = entity, mates, start, LIMIT
        BigWorld.callback(STEP, self.check)

    def cancel(self):
        self.entity = self.start = self.mates = None

    def check(self):
        if not self.active():
            return
        try:
            from gui.prb_control.dispatcher import g_prbLoader
            dispatcher = g_prbLoader.getDispatcher()
            entity = dispatcher.getEntity() if dispatcher is not None else None
            if entity is not self.entity or not entity.isCommander() or entity.isInQueue():
                self.finish()
                return
            others = others_in(entity)
            if roster(others) != self.mates or not all_ready(others):
                log('entrada cancelada: ha cambiado el peloton o alguien no esta listo')
                self.finish()
            elif entity.getPlayerInfo().isReady and entity.canPlayerDoAction().isValid:
                start = self.start
                self.finish()
                start()
            else:
                self.left -= 1
                if self.left > 0:
                    BigWorld.callback(STEP, self.check)
                else:
                    log('el servidor no ha confirmado el listo a tiempo')
                    self.finish()
        except Exception:
            self.finish()
            log_error()

    def finish(self):
        from gui.prb_control.events_dispatcher import g_eventDispatcher
        self.cancel()
        g_eventDispatcher.updateUI()


g_launch = Launch()


class CtrlWatch(object):
    """Mientras estoy listo, cambia el texto del boton al pulsar o soltar Ctrl."""

    def __init__(self):
        self.running = self.shown = False

    def begin(self):
        self.shown = ctrl_down()
        if not self.running:
            self.running = True
            BigWorld.callback(STEP, self.check)

    def check(self):
        self.running = False
        try:
            from gui.prb_control.dispatcher import g_prbLoader
            from gui.prb_control.events_dispatcher import g_eventDispatcher
            dispatcher = g_prbLoader.getDispatcher()
            if dispatcher is None or not can_unready(dispatcher.getEntity()):
                return
            self.running = True
            BigWorld.callback(STEP, self.check)
            if ctrl_down() != self.shown:
                self.shown = ctrl_down()
                g_eventDispatcher.updateUI()
        except Exception:
            log_error()


g_ctrl = CtrlWatch()


def platoon():
    from helpers import dependency
    from skeletons.gui.game_control import IPlatoonController
    return dependency.instance(IPlatoonController)


def after_states(presenter):
    """Aspecto del boton: las mismas combinaciones que ya usa el juego."""
    from gui.prb_control.settings import REQUEST_TYPE
    entity = presenter.prbEntity
    if not entity or not presenter.prbDispatcher:
        return
    if can_unready(entity):
        g_ctrl.begin()
    mode = button_mode(entity)
    if mode is None:
        return
    model = presenter.viewModel
    free = (getattr(presenter, '_PrebattlePresenter__enabled', True) and not g_launch.active()
            and not platoon().isInCoolDown(REQUEST_TYPE.SET_PLAYER_STATE))
    # BATALLA se ve como jefe listo; LISTO y NO LISTO, como miembro sin estarlo y estandolo
    model.getStates().update({model.ACTION_ENABLED: bool(free),
                              model.PLAYER_CREATOR: mode == BATTLE,
                              model.PLAYER_READY: mode != READY})


def on_click(presenter, event):
    """True si el clic ya esta atendido."""
    from gui.prb_control.settings import REQUEST_TYPE
    model = presenter.viewModel
    if event.get('action') not in (model.BATTLE_START_ACTION_TYPE,
                                   model.BATTLE_READY_ACTION_TYPE):
        return False
    entity = presenter.prbEntity
    mode = button_mode(entity)
    if mode is None:
        return False
    controller = platoon()
    if g_launch.active() or controller.isInCoolDown(REQUEST_TYPE.SET_PLAYER_STATE):
        return True

    mates = roster(others_in(entity))       # los de ahora, en el momento del clic

    def answered(accepted):
        if mode == BATTLE and accepted:
            g_launch.begin(entity, mates, presenter._PrebattlePresenter__startBattleHandler)

    # las funciones @adisp_async devuelven otra, que arranca al darle a quien avisar
    controller.togglePlayerReadyAction()(answered)
    return True


def after_tooltip(presenter):
    if button_mode(presenter.prbEntity) is not None:
        presenter.viewModel.setTooltip('')      # decia que hay que ponerse listo antes


def run_after(cls, name, extra):
    original = cls.__dict__[name]

    @functools.wraps(original)
    def wrapper(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        try:
            extra(self)
        except Exception:
            log_error()
        return result
    setattr(cls, name, wrapper)


def run_before(cls, name, extra):
    original = cls.__dict__[name]

    @functools.wraps(original)
    def wrapper(self, *args, **kwargs):
        try:
            if extra(self, *args, **kwargs):
                return None
        except Exception:
            log_error()
        return original(self, *args, **kwargs)
    setattr(cls, name, wrapper)


def init():
    try:
        from gui.impl.lobby.page.fight_start import FightStartPresenter
        from gui.impl.lobby.page.prebattle_presenter import PrebattlePresenter
        needed = ((PrebattlePresenter, '_PrebattlePresenter__setStates'),
                  (PrebattlePresenter, '_PrebattlePresenter__startBattleHandler'),
                  (PrebattlePresenter, '_onAction'),
                  (FightStartPresenter, '_onFightButtonUpdate'))
        missing = [name for cls, name in needed if name not in cls.__dict__]
        if missing:     # el juego ha cambiado: no tocar nada
            log('desactivado, el juego ya no tiene: %s' % ', '.join(missing))
            return
        run_after(PrebattlePresenter, '_PrebattlePresenter__setStates', after_states)
        run_before(PrebattlePresenter, '_onAction', on_click)
        run_after(FightStartPresenter, '_onFightButtonUpdate', after_tooltip)
        log('cargado')
    except Exception:
        log_error()
