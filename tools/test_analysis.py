import numpy as np
from analyze import peak_freq, midi, note
sr=44100;t=np.arange(int(sr*.264))/sr
for m in [27,29,30,32,36]:
    f=440*2**((m-69)/12);meas,_=peak_freq(np.sin(2*np.pi*f*t),sr);assert midi(meas)==m;assert abs(meas-f)<.1
assert note(30)=='F#2' and note(60)=='C5'
print('PASS: five synthetic bass pitch fixtures; FL note names')
