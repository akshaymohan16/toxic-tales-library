from scipy.io import wavfile
from scipy import signal
import numpy as np
fs=48000
def read(p):
    sr,x=wavfile.read(p)
    return signal.resample_poly(x.astype(float)/32768,fs//sr,1)
def band(x,cut,mode='lowpass'):
    return signal.sosfilt(signal.butter(2,cut,btype=mode,fs=fs,output='sos'),x,axis=0)
start=[.20,3.50,5.63,8.52,11.27,13.97,18.27,19.92,23.01,24.8,26.8,28.28,31.72,34.4,37.40]
from pathlib import Path
music=read('score.wav') if Path('score.wav').is_file() else np.zeros((42*fs,2))
assert music.shape==(42*fs,2)
n=len(music)
vo=np.zeros(n)
for i,t in enumerate(start):
    y=band(read('line%02d.wav'%i),92,'highpass')
    y=.60*np.tanh(2.35*y)
    rms=np.sqrt(np.mean(y**2))
    y*=min(1.35,.144/rms)
    s=int(t*fs)
    vo[s:s+len(y)]+=y
clock=np.arange(n)/fs
mix=vo[:,None]+music*np.interp(clock,[0,3.4,4,10,11,15,17.92,19.7,20.2,31.5,32.6,34,35.6,37.35,40.5,41.25,41.98],[1.02,1.3,1.15,.85,1.05,1.05,.42,.3,1.18,1.10,.45,.4,1.62,1.2,1.3,1.55,0])[:,None]
rng=np.random.default_rng(16)
def layer(x,t,amp,pan=.5):
    m=int(t*fs)
    x=x/max(1e-8,np.max(abs(x)))
    mix[m:m+len(x)]+=x[:,None]*np.sqrt(2*np.array([1-pan,pan]))*amp
def bead(t,f=350,amp=.085,pan=.5):
    x=np.arange(int(fs*.46))/fs
    b=np.sin(2*np.pi*f*(x+.72*x*x))*np.exp(-22*x)+.43*np.sin(4*np.pi*f*(x+.54*x*x))*np.exp(-33*x)
    layer(b*(1-np.exp(-700*x)),t,amp,pan)
def sweep(t,d,amp,flo=210,fhi=2000):
    x=np.arange(int(fs*d))/fs
    for pan in (.15,.85):
        layer(band(rng.normal(size=len(x)),[flo,fhi],'bandpass')*np.sin(np.pi*x/d)**2,t,amp,pan)
def impact(t,amp):
    x=np.arange(fs)/fs
    layer(np.sin(6.283*(46*x-1.6*np.exp(-30*x)))*np.exp(-5*x)*(1-np.exp(-72*x)),t,amp)
for t in [0.02,3.46,18.26,34.39]:impact(t,.135)
sweep(3.12,.8,.085,180,1200)
sweep(7.5,2,.079,120,3500)
sweep(9.18,1.1,.044,360,2600)
sweep(19.65,1.3,.092,155,1480)
bead(21.72,475,.078)
for t in [22,23,24,25,26,27]:
    for j in range(7):
        bead(t+rng.random(),rng.uniform(310,1300),rng.uniform(.004,.016),rng.uniform(.2,.8))
bead(28.52,570,.07)
sweep(29.35,1.19,.084,560,2700)
sweep(36.75,1.35,.082,98,1650)
sweep(39.35,1.44,.095,94,880)
mix=np.tanh(mix*1.10)*.94
wavfile.write('audio.wav',fs,(mix*32767).astype('<i2'))