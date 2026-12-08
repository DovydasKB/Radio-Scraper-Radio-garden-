import os
import sys
import time
import requests
import subprocess
import multiprocessing as mp
import re
from faster_whisper import WhisperModel



def setup_cuda_paths():
    if os.name == 'nt':
        nvidia_path = os.path.join(sys.prefix, "Lib", "site-packages", "nvidia")
        if os.path.exists(nvidia_path):
            for root, dirs, files in os.walk(nvidia_path):
                if 'bin' in dirs:
                    bin_path = os.path.join(root, 'bin')
                    os.add_dll_directory(bin_path)
                    os.environ['PATH'] = bin_path + os.pathsep + os.environ['PATH']

setup_cuda_paths()


# --- CONFIG ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEYWORDS = ["weather", "news", "traffic"]

STATIONS = {
    "Station_1": "STATION_ID_1",
    "Station_2": "STATION_ID_2",
    "Station_3": "STATION_ID_3"
}


def resolve_garden_url(code):
    url = f"https://radio.garden/api/ara/content/listen/{code}/channel.mp3"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        r = requests.get(url, headers=headers, allow_redirects=True, timeout=10, stream=True)
        if r.status_code == 200:
            return r.url
        else:
            # THIS WILL REVEAL IF YOU ARE BANNED/BLOCKED
            print(f" [API BLOCK] Station {code} rejected connection. Status Code: {r.status_code}")
            return None
    except Exception as e:
        print(f" [NETWORK ERROR] Station {code} failed: {e}")
        return None


def transcription_worker(queue, worker_id):
    print(f"[{worker_id}] AI ENGINE LOADED")
    try:
        model = WhisperModel("small", device="cuda", compute_type="int8")
    except Exception as e:
        print(f"[{worker_id}] CUDA unavailable ({e}), falling back to CPU")
        model = WhisperModel("small", device="cpu", compute_type="int8")

    while True:
        filepath = queue.get()
        if not filepath or not os.path.exists(filepath): continue

        t_start = time.time()
        fname = os.path.basename(filepath)
        print(f"[{worker_id}] SCANNING: {fname}...")

        try:
            segments, _ = model.transcribe(filepath, beam_size=10)
            transcript_content = []
            hit = False

            for s in segments:
                clean_text = s.text.strip()
                text_low = clean_text.lower()

                for word in KEYWORDS:
                    pattern = rf"\b{re.escape(word.lower())}\b"
                    if re.search(pattern, text_low):
                        hit = True
                        break

                timestamp = f"[{int(s.start // 60):02d}:{s.start % 60:05.2f}]"
                transcript_content.append(f"{timestamp} {clean_text}")

            if hit:
                txt_path = filepath.replace(".mp3", ".txt")
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(transcript_content))
                print(f"[{worker_id}] GOLD FOUND in {fname}! (Scan took {time.time() - t_start:.1f}s)")
            else:
                if os.path.exists(filepath):
                    os.remove(filepath)
                print(f"[{worker_id}] TRASH DELETED: {fname}")

        except Exception as e:
            if os.path.exists(filepath): os.remove(filepath)
            print(f"[{worker_id}] ERROR: {fname} failed: {e}")


def universal_recorder(name, code, queue):

    try:
        subprocess.run(['ffmpeg', '-version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print(f" CRITICAL: FFmpeg is MISSING or not in PATH for {name}!")
        time.sleep(60)
        return

    while True:
        stream_url = resolve_garden_url(code)
        if not stream_url:
            print(f"[{name}] Retrying in 30 seconds...")
            time.sleep(30)
            continue

        while True:
            timestamp = int(time.time())
            filename = os.path.join(BASE_DIR, f"{name}_{timestamp}.mp3")
            print(f"[{name}] URL Resolved! RECORDING STARTED...")
            cmd = ['ffmpeg', '-headers', 'User-Agent: Mozilla/5.0\r\nReferer: https://radio.garden/\r\n',
                   '-i', stream_url, '-t', '600', '-acodec', 'libmp3lame', '-ar', '16000', '-ac', '1',
                   filename, '-y', '-loglevel', 'quiet']
            try:
                subprocess.run(cmd)
                if os.path.exists(filename) and os.path.getsize(filename) > 100000:
                    queue.put(filename)
                else:
                    if os.path.exists(filename): os.remove(filename)
                    print(f"[{name}] Recording failed (File too small). Re-connecting...")
                    break
            except Exception as e:
                print(f"[{name}] FFmpeg Crash: {e}")
                break
        time.sleep(10)


if __name__ == "__main__":
    mp.set_start_method('spawn', force=True)
    job_queue = mp.Queue()
    mp.Process(target=transcription_worker, args=(job_queue, "GPU-Master")).start()
    for name, code in STATIONS.items():
        mp.Process(target=universal_recorder, args=(name, code, job_queue)).start()
    print("\n--- BUSTER LIVE (DIAGNOSTIC MODE) ---")

    while True:
        time.sleep(1)
