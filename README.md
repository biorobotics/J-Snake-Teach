# J-Snake Teach
Internal laboratory use. The old Studio is independent. The web page runs on 127.0.0.1:28717 and opens in simulation. No ROS or Tk dependency. Experimental HEBI Position output is disabled by default. Read [POS](POS.md) before use. No gains or torque commands. Disconnect stops local readers only.

Ubuntu 22.04 with Python 3.10
```
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.2.6 mujoco==3.3.7 hebi-py==2.16.2
python verify.py
sh launch.sh
```
For headless service use python serve.py. Forward with ssh -N -L 28717:127.0.0.1:28717 YOUR_ROBOT_HOST and open http://127.0.0.1:28717 on the laptop. Device discovery occurs on the server's network. Run directly on the robot laptop for hardware access. Windows Start_Teach.cmd uses the local Python environment, with .venv preferred.

Drag the red head in XZ, XY or YZ. The model uses 16 actual channel names and an ideal JS-003 base. The twelve downstream joints receive simulated bias compensation plus a spring with a slowly following reference and joint damping. At release the reference freezes at the current joint angles. The final four joints are held numerically. No physical anchor stability, wall contact or motor limits are validated here. Simulated pull logs contain applied force only. They are not force sensor data.

Live reads the named J-Snake group using HEBI SDK. Enter the exact family and optionally comma-separated ATI Net F/T IPv4 addresses. Change connections by stopping both logs and reconnecting. Wait for fresh samples. Confirm each serial/name, direction and offset separately. The viewer assumes the archived identity mapping. No automatic sign calibration. Device feedback rate requested at 100 Hz. HEBI logging writes native .hebilog plus JSONL. ATI sends one-sample requests on UDP 49152, retains raw counts in Fx,Fy,Fz,Tx,Ty,Tz order, sensor status and sequences. No conversion without calibration. A nonzero status means invalid data. Host monotonic and Unix receive times permit approximate alignment only. Separate device clocks are not hardware synchronized.

Stop logs individually before disconnect or shutdown. Use Ctrl+C in the server terminal after stopping. Closing a browser tab does not stop acquisition. Files stay on the host under feedback_logs. Replay uses a synthetic 50 Hz sequence unless a local feedback.jsonl is supplied. See [Position Following](Sim2Real.md) and [中文使用说明](中文使用说明.md). The last five modules from the tail through JS-004 are listed with IMU norms. Head position is FK relative to a fixed reference. Do not infer real anchor motion or safe hand guidance from this screen.

