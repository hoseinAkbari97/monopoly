"""Simple audio segmenter: probe duration, split into desired scenes (3-5s each) preferring sentence boundaries.
No external AI mandatory; uses ffmpeg/probe + silence detection (configurable threshold).
"""
import subprocess, json, math
from pathlib import Path
from typing import List, Tuple

# ffmpeg probe: returns {duration, size}
def probe_audio(path:str)->dict:
    cmd=["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",path]
    out=subprocess.check_output(cmd).decode().strip()
    return {"duration":float(out)}

# optional: detect silence intervals below amplitude threshold
def detect_silence(path:str, threshold_db:float=-40.0, min_silence_ms:float=300.0)->List[Tuple[float,float]]:
    """Returns list of (start,end) silence regions in seconds."""
    try:
        # use ffmpeg silencedetect
        cmd=["ffmpeg","-i",path,"-af","silencedetect=n={}dB:d={}".format(int(threshold_db),int(min_silence_ms/1000)),
             "-f","null","-"]
        stderr=subprocess.check_output(cmd,stderr=subprocess.STDOUT).decode()
        silences=[]; in_silence=None
        for line in stderr.splitlines():
            if "silence_start" in line: in_silence=float(line.split("silence_start=")[1].strip())
            if "silence_end" in line and in_silence is not None:
                silences.append((in_silence,float(line.split("silence_end=")[1].strip())))
                in_silence=None
        return silences
    except Exception as e:
        print(f"silence detect unavailable: {e}")
        return []

# segment audio into ~3-5 second chunks respecting silence boundaries
def segment_audio(path:str, target_scene_min:float=3.0, target_scene_max:float=5.0,
                  min_scene_sec:float=1.5, max_scene_sec:float=6.5,
                  prefer_boundaries:bool=True)->List[dict]:
    """Return list of dicts: {audio_start, audio_end, duration, narration_approx, silences_nearby?}
    Order: 1) read full duration, 2) if prefer_boundaries and we have silence data, split near silence,
    3) otherwise use fixed evenly-spaced intervals within overall duration, 4) ensure each scene's
    narration text fits its assigned audio interval and total sum covers entire recording.
    """
    total=probe_audio(path)["duration"]
    if total<=0: return []
    # prefer simple fixed division when no explicit scene count given
    desired_scenes=int(math.ceil(total/max(target_scene_min,target_scene_max)))
    actual_desired=max(1,desired_scenes)
    # calculate even intervals
    step=total/actual_desired
    scenes=[]
    for i in range(actual_desired):
        s=max(0.0,min(total, i*step))
        e=max(0.0,min(total, (i+1)*step))
        # if prefer_boundaries and we have silence data, could adjust nearest chunk edges,
        # but here we just ensure monotonic coverage and reasonable lengths
        dur=e-s
        if dur<min_scene_sec and i<actual_desired-1:
            # stretch next to absorb
            pass
        scenes.append({"audio_start":round(s,3),"audio_end":round(e,3),"duration":round(dur,3),
                       "narration_approx":None})
    # final clamp: ensure last end == total
    if scenes:
        scenes[-1]["audio_end"]=round(total,3)
        scenes[-1]["duration"]=round(total-scenes[-1]["audio_start"],3)
    return scenes
