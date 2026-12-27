# Third-party notices

MuJoCobra includes code ported from the projects below. Their licenses require keeping these
notices with the code.

Libraries that are installed with pip and not copied into this repository are not listed: MuJoCo,
MuJoCo Warp, NVIDIA Warp, PyTorch, RSL-RL and the rest of `requirements-lock.txt`. Their own
licenses apply.

The robot files in `mujocobra/assets/snakelib/` are the lab's private material, not third-party
code. See [mujocobra/assets/snakelib/README.md](mujocobra/assets/snakelib/README.md).

## Isaac Lab

**What was ported:** the terrain generators, as of Isaac Lab release v2.3.2.

| Isaac Lab source | MuJoCobra |
|---|---|
| `isaaclab/terrains/trimesh/mesh_terrains.py`: `random_grid_terrain` | `mujocobra/world.py`: `RandomGridGeometry` |
| `isaaclab/terrains/trimesh/mesh_terrains.py`: pyramid stairs | `mujocobra/isaac_terrain.py` |
| `isaaclab/terrains/height_field/hf_terrains.py` and `height_field/utils.py`: sloped pyramid, random uniform ground | `mujocobra/isaac_terrain.py` |
| `isaaclab/terrains/terrain_generator.py`: the field of tiles | `mujocobra/isaac_terrain.py` |

**Where:** https://github.com/isaac-sim/IsaacLab

**The license,** copied from the release's `LICENSE` file:

```text
Copyright (c) 2022-2025, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).

All rights reserved.

SPDX-License-Identifier: BSD-3-Clause

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice,
   this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors
   may be used to endorse or promote products derived from this software without
   specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
