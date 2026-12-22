import json
from pathlib import Path
from game_state import GameState

class Session:
    def __init__(self,size=9,walls=10,mode='Human vs Human',level='Medium'):
        if mode not in ('Human vs Human','Human vs Computer') or level not in ('Easy','Medium','Hard'):
            raise ValueError('Unknown game mode or AI level')
        self.game=GameState(size,walls); self.mode=mode; self.level=level; self.future=[]
    def play(self,action):
        if not self.game.apply_action(action): return False
        self.future.clear(); return True
    def undo(self):
        if not self.game.history: return False
        action=self.game.history[-1][1]; self.game.undo_action(); self.future.append(action); return True
    def redo(self):
        if not self.future: return False
        action=self.future[-1]
        if not self.game.apply_action(action): return False
        self.future.pop(); return True
    def save(self,path):
        data=dict(version=1,size=self.game.size,walls=self.game.wall_count,mode=self.mode,level=self.level,
                  actions=[h[1] for h in self.game.history],redo=list(reversed(self.future)))
        path=Path(path); tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(data,indent=2),encoding='utf-8'); tmp.replace(path)
    @classmethod
    def load(cls,path):
        data=json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('version')!=1: raise ValueError('Unsupported save format')
        obj=cls(data['size'],data['walls'],data['mode'],data['level'])
        for key in ('actions','redo'):
            if not isinstance(data[key],list): raise ValueError('Invalid action list')
            for raw in data[key]:
                if not isinstance(raw,list) or not obj.game.apply_action(tuple(raw)): raise ValueError('Illegal saved action')
        for _ in data['redo']: obj.undo()
        return obj
