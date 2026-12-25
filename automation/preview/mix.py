"""Mix original rain, synthetic water foley and Toxic Tales narration. No music."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy import signal
from math import gcd
R=48000
T=32.5
starts=[0.02,1.76,3.21,6.21,9.09,13.27,15.60,18.75,22.07,23.79,27.23,28.65]
folder=Path('preview-inputs')
def read(filename):
    rate,a=wavfile.read(folder/filename)
    a=a.astype(np.float64)/32768.
    if a.ndim==2: a=a.mean(axis=1)
    if rate!=R: a=signal.resample_poly(a,R//gcd(rate,R),rate//gcd(rate,R))
    return a
def filt(a,lo,hi):
    return signal.sosfilt(signal.butter(2,[lo,hi],fs=R,btype='bandpass',output='sos'),a)
def mix():
    a=np.zeros((round(R*T),2))
    t=np.arange(len(a))/R
    rng=np.random.default_rng(16)
    def stamp(start,w,pan=0):
        i=round(start*R)
        n=min(len(a)-i,len(w))
        if n>0:
            a[i:i+n]+=w[:n,None]*np.sqrt([1-pan,1+pan])
    # Original rain recording or an original generated noise bed for a fresh build.
    if (folder/'rain.wav').exists():
        b=read('rain.wav')[:len(t)]
        assert len(b)==len(t)
        bed=np.tanh(b*30)*.28
    else:
        bed=filt(rng.normal(size=len(t)),1400,9500)*.014
    level=np.interp(t,[0,1.5,2.4,4,8,11,15,19,21.7,23.25,23.36,26.8,28.5,29.4,32.2,32.5],
                    [.72,.56,.67,.91,.57,.45,.65,.82,1.,1.,.04,.02,.22,.78,.85,.66])
    for ch in range(2):
        noise=filt(rng.normal(size=len(t)),570,8100)
        a[:,ch]=(bed+noise*.009)*level
    def drop(start,amp,base,pan=0):
        x=np.arange(int(R*.21))/R
        s=np.sin(2*np.pi*base*(x+3.1*x*x))*.9*np.exp(-x*39)
        s+=.24*filt(rng.standard_normal(len(x)),2600,12800)*np.exp(-45*x)
        s*=np.minimum(1,x*880)
        stamp(start,amp*s,pan)
    def sweep(start,duration,amp,pan=0):
        x=np.arange(int(R*duration))/R
        s=filt(rng.normal(size=len(x)),180,1650)
        stamp(start,.75*amp*s*np.sin(np.pi*x/duration)**2,pan)
    def impact(s,v):
        x=np.arange(int(R*.44))/R
        w=1.1*np.sin(2*np.pi*(x*47+.98*(1-np.exp(-150*x))))*np.exp(-15*x)
        crack=filt(rng.standard_normal(len(x)),490,7300)*np.exp(-18*x)
        stamp(s,v*(w+.91*crack)*np.minimum(1,x*700))
        for i in range(14):drop(s+.05+rng.random()**2*.42,v*.14,490+rng.random()*1610,rng.uniform(-.6,.6))
    sweep(1.48,.46,.165)
    drop(1.81,.11,970,-.25)
    sweep(3.21,.69,.195)
    impact(3.839,.245)
    sweep(5.32,.68,.22,.25)
    drop(5.99,.23,364)
    sweep(8.82,.42,.14)
    drop(9.095,.097,1410,.35)
    sweep(10.65,.72,.166)
    drop(11.98,.11,446)
    drop(12.09,.06,847)
    sweep(13.01,.57,.101)
    drop(13.27,.14,763)
    sweep(15.39,.33,.2)
    impact(16.76,.131)
    impact(19.72,.123)
    for i in range(97):
        drop(rng.uniform(15.86,23.19),rng.uniform(.003,.016),rng.uniform(670,2560),rng.uniform(-.75,.75))
    sweep(23.11,.26,.18)
    drop(24.58,.043,720,-.3)

    sweep(28.42,.52,.157)
    impact(29.73,.227)
    sweep(30.60,.48,.12)
    drop(31.87,.17,625,-.3)
    drop(31.97,.071,1120,.32)
    for i,st in enumerate(starts):
        w=filt(read(f'line{i:02}.wav'),74,10800)
        w=.62*np.tanh(w*2.35)
        w[-640:]*=np.linspace(1.,0.,640)
        stamp(st,w)
    a[-4200:]*=np.linspace(1,0,4200)[:,None]
    wavfile.write('review-mix.wav',R,(np.clip(a*1.14,-.96,.96)*32767).astype('<i2'))
if __name__=='__main__':mix()
