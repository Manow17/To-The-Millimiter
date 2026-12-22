# The land around Borgo Vespro

World: x east, y north, z up, metres; 4096 m square centred on the town. Sun from (.62, -.50, .60).

## Town wall and gates
The Corso leaves the town through a west and an east gate, the third street from the east (column 3) through a north gate.

| Gate | Street node | Gate centre | Road takes over at |
| --- | --- | --- | --- |
| West | (0,2) = (-94,-1) | (-116,-2.9) | (-126,-3.7) |
| East | (5,2) = (93,-2) | (116,-4.4) | (126,-5.4) |
| North | (3,4) = (16,67) | (14.3,86) | (13.5,97) |

Cobbles run 8.4 m wide from the node through the gate to 2 m past the takeover point, at the town's `height(x,y)`.
The land outside stands about 2.5 m below the street level at the foot of the wall and falls away from there.

Outer face of the wall, counter-clockwise:
(-112,-84) (-58,-84) (-58,-82) (56,-82) (56,-84.5) (108,-84) (116,-66) (115,-20) (117,20) (114,62) (104,84) (60,86) (14,87) (-30,85) (-80,87) (-108,80) (-117,50) (-114,10) (-116,-40) (-118,-68)

## Models
Same conventions as `town/assets.py`. `look` has two spare bytes: z = baked ambient occlusion (0 means none baked, else 1..255 = dark..open), w = how far the wind moves the vertex (0..255).
