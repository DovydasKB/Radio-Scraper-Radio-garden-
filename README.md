# Radio-Scraper (Radio garden)


An automated, multi-process Python tool that continuously records live internet radio streams in 10-minute segments via Radio Garden, transcribes them locally using AI (`faster-whisper`), and preserves the full 10-minute audio and timestamped transcript as a context window whenever a target keyword is detected.

## Features

* **Concurrent Multi-Station Recording:** Uses Python's `multiprocessing` to record multiple radio streams simultaneously in 10-minute chunks (`16kHz`, mono MP3 via FFmpeg).
* **Local AI Transcription:** Powered by `faster-whisper` (`small` model, `int8` quantization) with automatic NVIDIA CUDA GPU acceleration and seamless CPU fallback.
* **Exact Keyword Matching:** Scans transcripts using regex word-boundary matching (`\b`) to avoid false positives.
* **10-Minute Context Window & Auto-Cleanup:** If a keyword is detected anywhere within a 10-minute recording, the entire `.mp3` segment and its full timestamped `.txt` transcript are saved to preserve complete surrounding context. Segments without matches are automatically deleted to save disk space.
* **Resilient Streaming:** Automatically handles stream drops, API rejections, and network errors with built-in retry logic.

## Prerequisites

* **Python 3.9+**
* **FFmpeg:** Must be installed and available in your system `PATH`.
  * *Windows:* `winget install Gyan.FFmpeg` (or download from [ffmpeg.org](https://ffmpeg.org/))
  * *Linux (Ubuntu/Debian):* `sudo apt install ffmpeg`
  * *macOS:* `brew install ffmpeg`
* **NVIDIA GPU (Optional):** Recommended for significantly faster transcription. If unavailable, the script automatically falls back to CPU.

## Installation

1. Clone the repository:
   ```bash
   git clone [https://github.com/yourusername/your-repo-name.git](https://github.com/yourusername/your-repo-name.git)
   cd your-repo-name
