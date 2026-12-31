# -*- coding: utf-8 -*-
import sys,types,imp
sys.dont_write_bytecode=True
import os
ROOT=os.path.dirname(os.path.abspath(__file__)); REF=os.environ.get('WOT_REF',os.path.join(os.path.dirname(ROOT),'src'))   # clones de consulta, ver README
E=REF+'/eu/sources/res/scripts/'
def mod(n,**k):
    m=types.ModuleType(n); m.__path__=[]; m.__dict__.update(k); sys.modules[n]=m
    if '.' in n: p,c=n.rsplit('.',1); setattr(sys.modules[p],c,m)
    return m
class NS(object):
    def __init__(s,**k): s.__dict__.update(k)
cbs=[]
KEYS=set(); mod('BigWorld',callback=lambda t,f:cbs.append(f),isKeyDown=lambda k:k in KEYS); mod('Keys',KEY_LCONTROL=1,KEY_RCONTROL=2)
def step():
    q=cbs[:]; del cbs[:]
    for f in q: f()
def _boom(*a): import traceback; traceback.print_exc()
mod('debug_utils',LOG_WRAPPED_CURRENT_EXCEPTION=_boom,LOG_ERROR=_boom); mod('soft_exception',SoftException=Exception)
adisp=imp.load_source('adisp',E+'client_common/adisp.py')      # el adisp real del juego
for n in 'gui gui.prb_control gui.prb_control.entities gui.prb_control.entities.base gui.prb_control.entities.base.squad gui.impl gui.impl.lobby gui.impl.lobby.page skeletons skeletons.gui'.split(): mod(n)
CNS,NOVEH=33,7
mod('gui.prb_control.settings',UNIT_RESTRICTION=NS(COMMANDER_VEHICLE_NOT_SELECTED=CNS),REQUEST_TYPE=NS(SET_PLAYER_STATE=5))
class P(object):
    ids=0
    def __init__(s,ready=False,me=False,arena=False): P.ids+=1; s.dbID=P.ids; s.isReady,s.me,s.arena=ready,me,arena
    def isCurrentPlayer(s): return s.me
    def isInArena(s): return s.arena
class SquadEntity(object):
    def __init__(s,others,commander=True): s.me=P(me=True); s.others=others; s.com=commander; s.queue=False; s.veh=True; s.started=0; s.lag=False
    def isCommander(s): return s.com
    def isInQueue(s): return s.queue
    def getPlayerInfo(s): return s.me
    def getID(s): return 1
    def getUnit(s,unitMgrID=None): return (1,'u')
    def getSlotsIterator(s,a,b): return iter([NS(player=p) for p in [s.me]+s.others]+[NS(player=None)])
    def canPlayerDoAction(s):       # como BalancedSquadSlotsValidator
        if not s.veh: return NS(isValid=False,restriction=NOVEH)
        if s.com and s.others and not s.me.isReady: return NS(isValid=False,restriction=CNS)
        return NS(isValid=True,restriction='')
mod('gui.prb_control.entities.base.squad.entity',SquadEntity=SquadEntity)
D=NS(e=None); D.getEntity=lambda:D.e
mod('gui.prb_control.dispatcher',g_prbLoader=NS(getDispatcher=lambda:D))
pres=[]
mod('gui.prb_control.events_dispatcher',g_eventDispatcher=NS(updateUI=lambda:[p._PrebattlePresenter__setStates() for p in pres]))
class Ctl(object):
    cool=False; refuse=False
    def isInCoolDown(s,t): return s.cool
    @adisp.adisp_async
    @adisp.adisp_process
    def togglePlayerReadyAction(s,skipAmmocheck=False,callback=None):
        if s.refuse: callback(False); return
        yield lambda callback: callback(None)
        if not D.e.lag: D.e.me.isReady=not D.e.me.isReady
        callback(True)
C=Ctl()
mod('helpers',dependency=NS(instance=lambda k:C)); mod('skeletons.gui.game_control',IPlatoonController=1)
class PrebattlePresenter(object):
    def __init__(s): s.dialogs=0; s.st={}; s.viewModel=NS(ACTION_ENABLED='on',PLAYER_CREATOR='jefe',PLAYER_READY='listo',BATTLE_START_ACTION_TYPE='start',BATTLE_READY_ACTION_TYPE='ready',getStates=lambda:s.st); s.__enabled=True
    prbEntity=property(lambda s:D.e); prbDispatcher=property(lambda s:D)
    def __setStates(s):
        e=D.e; s.st.update(on=e.canPlayerDoAction().isValid and s.__enabled,jefe=e.com,listo=e.me.isReady)
    def show(s): s.__setStates(); return (s.st['on'],s.st['jefe'],s.st['listo'])
    def _onAction(s,ev):
        if ev.get('action') in('start','ready'): s.__startBattleHandler()
    def __startBattleHandler(s):
        e=D.e
        if not e.canPlayerDoAction().isValid: return
        if e.com and any(not p.isReady for p in e.others): s.dialogs+=1    # aviso normal del juego
        e.started+=1
class FightStartPresenter(object):
    prbEntity=property(lambda s:D.e)
    def __init__(s): s.tip=None; s.viewModel=NS(setTooltip=lambda t:setattr(s,'tip',t))
    def _onFightButtonUpdate(s): s.viewModel.setTooltip('ponte listo')
mod('gui.impl.lobby.page.prebattle_presenter',PrebattlePresenter=PrebattlePresenter); mod('gui.impl.lobby.page.fight_start',FightStartPresenter=FightStartPresenter)
m=imp.load_source('m',ROOT+'/src/res/scripts/client/gui/mods/mod_platoon_quick_ready.py'); m.init()
p=PrebattlePresenter(); pres.append(p); f=FightStartPresenter()
def go(o,**k): D.e=SquadEntity(o,**k); del cbs[:]; m.g_launch.cancel(); m.g_ctrl.running=False; KEYS.clear(); C.cool=C.refuse=False; p.dialogs=0; return D.e
READY,BATTLE=(True,False,False),(True,True,True)
def click(a='start'): p._onAction({'action':a})
def run(n=60):
    for _ in range(n): step()
# 1. el caso de Daniel: listo yo, despues el otro -> NO entra solo
mate=P(); e=go([mate]); assert p.show()==READY; f._onFightButtonUpdate(); assert f.tip==''
click('ready'); assert e.me.isReady and e.started==0
mate.isReady=True; m.sys if 0 else None; run(); assert e.started==0 and p.show()==BATTLE
click(); assert e.started==1 and p.dialogs==0
# 2. listo yo, el otro no: puedo entrar, con el aviso del juego
e=go([P()]); click('ready'); run(); assert e.started==0 and p.show()==BATTLE; click(); assert e.started==1 and p.dialogs==1
# 3. todos listos menos yo: un clic
e=go([P(True),P(True)]); assert p.show()==BATTLE; click(); assert e.started==0; run(); assert e.started==1
# 4. con retraso del servidor; doble clic no hace nada
e=go([P(True)]); e.lag=True; click(); click(); run(5); assert e.started==0 and p.show()[0] is False; e.me.isReady=True; run(); assert e.started==1
e=go([P(True)]); e.lag=True; click(); run(); assert e.started==0 and not m.g_launch.active(); e.me.isReady=True; run(); assert e.started==0
# 5. entre 3: falta uno
e=go([P(True),P()]); assert p.show()==READY; click('ready'); e.others[1].isReady=True; run(); assert e.started==0
# 6. rechazo, enfriamiento, en partida
e=go([P(True)]); C.refuse=True; click(); run(); assert e.started==0 and not m.g_launch.active()
e=go([P()]); C.cool=True; assert p.show()[0] is False; click('ready'); assert not e.me.isReady
e=go([P(True,arena=True)]); assert p.show()==READY
# 7. no tocar: miembro, solo, sin tanque valido, cambio de modo a mitad
e=go([P()],commander=False); assert p.show()==(True,False,False); f._onFightButtonUpdate(); assert f.tip=='ponte listo'
e=go([]); assert p.show()==(True,True,False); click(); assert e.started==1
e=go([P(True)]); e.veh=False; assert p.show()[0] is False; click(); run(); assert not e.me.isReady and e.started==0
e=go([P(True)]); e.lag=True; click(); D.e=object.__new__(SquadEntity); D.e.__dict__.update(e.__dict__); D.e.me=P(True,True); run(); assert e.started==0 and D.e.started==0
# 8. Ctrl: no listo, y al soltar vuelve a batalla
UNREADY=(True,False,True)
for others in ([P()],[P(True)]):
    e=go(others); e.me.isReady=True; assert p.show()==BATTLE
    KEYS.add(1); step(); step(); assert (p.st['on'],p.st['jefe'],p.st['listo'])==UNREADY
    KEYS.clear(); step(); step(); assert (p.st['on'],p.st['jefe'],p.st['listo'])==BATTLE
    KEYS.add(2); click('ready'); assert not e.me.isReady and e.started==0; run(); assert e.started==0 and not cbs
    KEYS.clear(); assert p.show()==(BATTLE if others[0].isReady else READY)
e=go([P()]); e.me.isReady=True; KEYS.add(1); C.cool=True; assert p.show()[0] is False; click(); assert e.me.isReady and e.started==0
e=go([P()],commander=False); e.me.isReady=True; KEYS.add(1); assert p.show()==(True,False,True)
e=go([P(True)]); KEYS.add(1); assert p.show()==BATTLE; click(); run(); assert e.started==1
# 9. mientras se espera al servidor cambia algo: no entra, y no se queda pendiente
def gone(e): del e.others[0]
def alone(e): del e.others[:]
def unready(e): e.others[0].isReady=False
def swap(e): e.others[0]=P(True)
def joins(e): e.others.append(P(True))
def joins_unready(e): e.others.append(P())
def arena(e): e.others[1].arena=True
for change in (gone,alone,unready,swap,joins,joins_unready,arena):
    for late in (True,False):       # el cambio llega antes que mi listo, o a la vez
        e=go([P(True),P(True)]); e.lag=True; click()
        if late: run(3); assert m.g_launch.active()
        change(e)
        if late: run(2); assert not m.g_launch.active(),change
        e.me.isReady=True; run(); assert e.started==0 and p.dialogs==0 and not m.g_launch.active(),change
        for o in e.others: o.isReady,o.arena=True,False
        run(); assert e.started==0,change               # aunque vuelva a estar todo bien
        assert p.show()==BATTLE; click(); assert e.started==1,change      # otro clic, y entra
e=go([P(True)]); e.lag=True; click(); unready(e); run(3); e.others[0].isReady=True; e.me.isReady=True; run(); assert e.started==0
# el cambio llega entre el clic y la respuesta del servidor
real=Ctl.togglePlayerReadyAction
def slow(s): return lambda cb:(e.others.pop(),setattr(e.me,'isReady',True),cb(True))
Ctl.togglePlayerReadyAction=slow; e=go([P(True),P(True)]); click(); run(); assert e.started==0; Ctl.togglePlayerReadyAction=real
assert not m._errors, m._errors
print 'OK'
