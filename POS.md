# HEBI Position / 实机关节位置输出

Experimental, mock tested only. 默认关闭。位置跟随可能产生显著驱动力，不能据此假设可以手拉或带载。先独立核验安装方向、零位、位置环增益、机械限位、独占控制、支撑和硬件急停。软件停止仅停止后续发送，不保证制动或保持。

The backend consumes the 16 named feedback channels and sends position in rad to a separate group of provisioned Reaching modules. No effort, velocity or gain fields are written. Anchor is preview only. Current angles initialize the reference. Each new feedback frame applies the bounded shadow reference update. POS TX indicates SDK submission, not verified tracking.

1. Keep normal simulation and Shadow runs unprovisioned. Test with python -m unittest discover and python verify.py.
2. Only on the verified robot host create ignored hardware.local.json alongside serve.py. JSON fields are family (string), serials (ordered object mapping exact Reaching names to device serial strings), bounds_rad (object mapping each of those names to its verified [min,max] inside ±1.5708 rad), max_speed_rad_s (positive, at most 0.6). No example identifiers or assumed physical limits are supplied. Never commit this file.
3. For an independently supervised bench test, start the backend with JSNAKE_POSITION_OUTPUT=1 sh launch.sh. Connect Live using the exact family. Verify the feedback mapping. Select HEBI Position and exactly the provisioned group. Set velocity at or below the configured cap, increment ≤0.012 rad and tracking error ≤0.2 rad. The ordinary Shadow defaults may exceed these ceilings. Prepare then explicitly enable. Do not run a second command source.
4. Stop TX ends software updates. A 50 ms SDK command lifetime, feedback timeout of 100 ms and operator lease of 2 s are separate mechanisms. A browser tab closure is not an immediate stop. Hardware response on expiry must be independently verified. Stop and reprovision without the environment flag for read-only use.

[HEBI control concepts](https://docs.hebi.us/core_concepts.html)
