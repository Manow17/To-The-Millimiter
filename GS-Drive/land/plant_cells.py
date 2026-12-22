"""Where every plant sits in the two plant layers, shared by plant_textures.py (paints them) and plants.py (cuts cards from them).
Pixels of the 1024 px layer: x, y, width, height, y down. Each plant's stem starts at the middle of its lower edge."""
CELLS={'sprigs':dict(cypress=(0,0,256,512),pine=(256,0,256,512),oak=(512,0,512,512),olive=(0,512,512,512),broad=(512,512,512,512)),
       'crops':dict(vine=(0,0,512,512),flower_a=(512,0,256,256),flower_b=(768,0,256,256),flower_back=(512,256,256,256),bark=(768,256,256,256),
                    stalk=(0,512,256,512),row=(256,512,256,512),lavender=(512,512,256,512),broom=(768,512,256,512))}
VINE=330      # leaves alone fill the upper rows of the vine cell, grapes hang below
# Single sunflower leaves inside the stalk cell: foot x, y, heading in degrees (0 right, 90 down), length.
LEAVES=[(101,62,196,62),(155,98,-14,66),(100,142,172,74),(156,180,12,78),(98,224,186,80),(158,262,-6,84),(97,306,170,82),(159,344,14,84),(96,390,190,82),(160,428,-4,82),(97,470,176,78)]
