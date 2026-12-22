"""Texture array layout shared by textures.py (system Python) and kit.py (Blender): order, and metres per tile."""
LAYERS=[('plain',1.),('plaster',4.),('peeling',4.),('ashlar',3.),('cobbles',2.4),('slabs',3.),('roof',2.2),('planks',1.),
        ('brick',2.),('fabric',.5),('travertine',2.5),('asphalt',4.),('leaves',1.),('signs',1.),('posters',1.),
        ('sprigs',1.),('crops',1.),('roadsigns',1.)]
# The signs layer holds 2 x 10 boards; the posters and roadsigns layers 4 x 4 cells; leaves, sprigs and crops 2 x 2 plants.
SHOPS=['PANIFICIO RICCI','BAR CENTRALE','GELATERIA LUNA','FARMACIA','TABACCHI','TRATTORIA NONNA PIA','ALIMENTARI','LIBRERIA','FERRAMENTA','BARBIERE','FIORAIO','PIZZERIA VESPRO','OREFICERIA','ENOTECA','MACELLERIA','SARTORIA','OFFICINA','CARTOLERIA','ALBERGO SOLE','PESCHERIA']
