"""Prepare explicit reconstructed LR6/7 snapshots without changing LR5 history."""
from pathlib import Path
import subprocess,re

base=Path('C:/Web/stages');base.mkdir(exist_ok=True)
def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),'-c','safe.directory='+str(repo).replace('\\','/'),*args],text=True,encoding='utf-8')
for stage in [6,7]:
    for kind,repo in [('frontend',Path('C:/Web/Battery-type-frontend')),('backend',Path('C:/Web/Battery-type'))]:
        target=base/f'{kind}-lab{stage}';branch=f'battery_type-lab{stage}'
        if target.exists():raise RuntimeError('Stage worktree already exists: '+str(target))
        git(repo,'worktree','add','-b',branch,str(target),'HEAD')
        if kind=='frontend':
            for mode in ['development','production']:(target/f'.env.{mode}').write_text(f'VITE_BATTERY_TYPE_STAGE={stage}\n',encoding='utf-8')
            p=target/'src/pages/GridPage.tsx';s=p.read_text(encoding='utf-8');s=re.sub(r'import \{ BatteryTypeImageSearch \} from .*?;\n','',s);s=s.replace('  labStage,\n','').replace('    [loadedScope, setLoadedScope] = useState(""),\n','').replace('          setLoadedScope(`${minCapacity}:${page}:${refresh}`);\n','');s=re.sub(r'      \{labStage >= 8 && <BatteryTypeImageSearch.*?      />\}', '',s,flags=re.S);p.write_text(s,encoding='utf-8')
            p=target/'src/pages/FeedPage.tsx';s=p.read_text(encoding='utf-8');s=re.sub(r'import \{ BatteryTypeModel \} from .*?;\n','',s);s=s.replace('  labStage,\n','');a=s.index('  useEffect(() => {\n    if (!item?.id');b=s.index('  async function like()',a);s=s[:a]+s[b:];s=re.sub(r'\{labStage >= 8 \? <BatteryTypeModel.*?/> : (<video.*?/>)\}',r'\1',s,flags=re.S);p.write_text(s,encoding='utf-8')
            p=target/'src/modules/store.ts';s=p.read_text(encoding='utf-8').replace('import { clipReducer } from "./clipCache";\n','').replace(', clip: clipReducer','');p.write_text(s,encoding='utf-8')
            for relative in ['src/components/BatteryTypeImageSearch.tsx','src/components/BatteryTypeModel.tsx','src/modules/clipCache.ts','src/modules/clip.worker.ts']:
                path=target/relative
                assert path.resolve().is_relative_to(target.resolve())
                path.unlink()
            instructions=f'ЛР{stage}: React/Redux/Axios, сессии, создание и публикация, лайки, EAV.'
            instructions+=' Видео вместо 3D; CLIP и асинхронный доп отсутствуют в интерфейсе.'
            instructions+=' Фиксированная ширина 420px, без PWA/HTTPS.' if stage==6 else ' Адаптивность, PWA, HTTPS и два маршрута proxy.'
            instructions+='\nЗапуск: npm ci; npm run dev. Для этой ветки используйте backend battery_type-lab'+str(stage)+'. Порт Vite 5401; API 5400.\n'
        else:
            p=target/'battery-runtime-backend/.env.example';s=p.read_text(encoding='utf-8');s+='\nBATTERY_TYPE_ENABLE_ASYNC=false\n';p.write_text(s,encoding='utf-8')
            instructions=f'ЛР{stage}: NestJS API на 5400, PostgreSQL, Redis и MinIO. Асинхронный доп отключён BATTERY_TYPE_ENABLE_ASYNC=false.\nДля запуска скопировать .env.example в .env в battery-runtime-backend и использовать start-lab8.ps1 (инициализация общей учебной схемы) либо npm run build; npm start при готовых хранилищах.\n'
        (target/'README.md').write_text(instructions+'\nЭто подготовленный снимок соответствующего этапа из актуальной кодовой базы, а не утверждение о первоначальной исторической версии. Ветка ЛР5 сохранена без изменений. Финальная версия с допами — battery_type-lab8.\n',encoding='utf-8')
        git(target,'add','--all')
        git(target,'commit','-m',f'Prepare reconstructed battery_type lab {stage} {kind} snapshot')
        print(kind,branch,git(target,'rev-parse','--short','HEAD').strip())
