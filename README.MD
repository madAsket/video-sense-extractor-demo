# Video Sense Extractor Demo

Python demo that slices videos into per-second frames and transcribes the audio with the OpenAI API. Outputs are stored alongside timestamps for later analysis.

## Prerequisites
- Python 3.12+ with Pipenv installed
- FFmpeg available on your PATH
- OpenAI access to a transcription model

## Setup
1) Install dependencies: `pipenv install`
2) Configure environment variables (Pipenv loads `.env` automatically):
```
OPEN_AI_API_KEY=your_openai_key
TRANSCRIPTION_MODEL=gpt-4o-transcribe
```

## How to run
1) Drop the video files you want to analyze into `video/`
2) Start the pipeline: `pipenv run start`
3) Results: frames (`*.jpg`) and transcripts (`*.txt`) appear in `extracted_data/<timestamp>_<original_filename>/`

`tmp/` is used for short-lived audio chunks and can be safely cleared between runs.

## Next steps

##### Scalability
1. Parallelize frame and transcript generation through a task queue on Redis and a pool of workers
2. To generate ~300 screenshots/second, we could:
	1. Move away from ffmpeg processes, as they are a bottleneck. Switch to PyAV or GPU decoding + fast I/O (NVME), 16+ RAM.
	2. Pre-compress video to 720p or less.
3. Considering that 1,000 videos require running 300 tasks/second for transcription (~15-minute video), and OpenAI's limit is 10,000 RPM, it is worth having several OpenAI accounts and calculating the limits for each of them.

##### Resilience
1. Regenerating frames/transcripts when API errors occur
2. Detailed handling of exceptions and errors with logging and monitoring
3. Validation of incoming video files (format, codec, duration).

#####  Accuracy 
1. Heuristic or AI layer for detecting hallucinations and non-speech transcripts (music, noise, etc.)
2. Improving transcription quality around truncated phrases using overlapping sliding window
3. If the last audio frame is too short or has no frame, its transcript can either be:
	- attached to the previous interval
	- marked as a tail without a frame.
    
##### System design
1. Organize the code into a modular system based on SOLID principles and dependency injection:
	1. Storage layer for images and transcripts (file system/S3/DB etc)
	2. Transcriber layer (OpenAI/other LLM)
	3. FrameExtractor layer (ffmpeg/PyAV/GPU).