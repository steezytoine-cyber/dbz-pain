"""Keep ultimate eligibility tied to the selected form, including CPU routes."""
from pathlib import Path
import subprocess
import tempfile
import power_scale

# One explicit route per logical form. Reused techniques need a deliberate entry.
GOHAN = ('SUPER KAMEHAMEHA', 'RAGING MASENKO', 'FATHER-SON KAMEHAMEHA')
FLASH = 'FINAL FLASH / PAIN RUSH'
ROUTES = {
    'teen_gohan': GOHAN,
    'vegeta': (FLASH, FLASH, FLASH, FLASH, FLASH, 'DESTRUCTION / +F FLASH'),
}


def validate():
    for slug, forms in power_scale.PROFILES.items():
        if slug not in ROUTES or len(ROUTES[slug]) != len(forms) or not all(ROUTES[slug]):
            raise ValueError(f'{slug} needs an ultimate assignment for every form')


def cards(render, folder):
    # Slot 0 is base, 1 is the existing SSJ2 wheel. Only two of five plates
    # contain the ultimate name. The shared lit Triangle also needs the solo label.
    result = []
    for form, index in ((0,0), (1,2)):
        paths = render('gohan', str(folder / str(form)), form=form)
        for group in ((2100,2102,2104) if form == 0 else (2100,2104)):
            result.append(dict(grp=group,idx=index,path=paths[group],ax=0,ay=0))
    program = Path(__file__).with_name('build_phase25_assets.swift')
    subprocess.run(['swift','-module-cache-path','/tmp/swift_cache',str(program),
                    str(program.parents[1]),str(folder),'--solo-banners',*GOHAN[:2]],check=True)
    for i in (0,1):
        result.append(dict(grp=2086,idx=i+1,path=folder/f'solo-{i}.png',ax=0,ay=0))
    return result


def bake(root, render, replace):
    validate()
    with tempfile.TemporaryDirectory(prefix='pain-solo-') as tmp:
        art = cards(render, Path(tmp))
        for slug in ('teen_gohan','teen_gohan_ssj'):
            replace(Path(root)/'ikemen/chars'/slug/(slug+'.sff'), art)
