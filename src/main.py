import math
import os
import uuid
from datetime import datetime
from os import listdir, mkdir
from os.path import isfile, join

import ffmpeg
from openai import OpenAI
from pydub import AudioSegment

API_KEY = os.environ.get("OPEN_AI_API_KEY")
TRANSCRIPTION_MODEL = os.environ.get("TRANSCRIPTION_MODEL")
VIDEO_FILES_DIR = "./video"
EXTRACTED_DATA_DIR = "./extracted_data"
TMP_DIR = "./tmp"
FRAME_STEP_MS = 1000

ai_client = OpenAI(api_key=API_KEY)

### UTILS ###

def get_data_filename(time_ms:int, format:str="jpg") -> str:
    if time_ms <= FRAME_STEP_MS:
        return f'{0}-{FRAME_STEP_MS}.{format}'
    return f'{time_ms-FRAME_STEP_MS}-{time_ms}.{format}'

def generate_data_directory(postfix:str) -> str:
    dirname = f'{datetime.now().strftime("%Y-%m-%d_%H-%M-%S.%f")}_{postfix}'
    data_dir = join(EXTRACTED_DATA_DIR, dirname)
    mkdir(data_dir)
    return data_dir

def create_tmp_dir():
    if not os.path.exists(TMP_DIR):
        mkdir(TMP_DIR)
        
### VIDEO FUNCTIONS ###

def get_video_duration(video_filepath:str) -> dict:
    duration_data = {"duration": 0.0, "frame_duration" : 0.0}
    try:
        probe = ffmpeg.probe(video_filepath)
        video_stream = next((stream for stream in probe['streams'] 
                             if stream['codec_type'] == 'video'), None)
        duration = float(video_stream['duration'])
        duration_data["duration"] = duration
        nb_frames = int(video_stream['nb_frames'])
        duration_data["frame_duration"] = duration / nb_frames  
        return duration_data
    except ffmpeg.Error as e:
        print(e.stderr)
        return duration_data

def generate_frame(in_filename:str, out_path:str, time:float):
    if time < 1:
        kwargs = {"sseof" : time}
    else:
        kwargs = {"ss": time}
    try:
        (
            ffmpeg
            .input(in_filename, **kwargs)
            .output(out_path, vframes=1)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
    except ffmpeg.Error:
        print("Frame skipped")

def generate_frames(video_filepath:str, data_directory:str):
    video_data = get_video_duration(video_filepath=video_filepath)
    duration = video_data["duration"]
    frame_duration = video_data["frame_duration"]
    print(f'VIDEO DURATION: {duration}')
    frame_step = FRAME_STEP_MS / 1000 # Convert Ms to seconds
    frame_counter = 0
    while frame_counter < duration:
        if (duration - frame_counter) < frame_step:
            frame_counter = duration
            frame_time = -frame_duration # Getting the last frame of the video
        else:
            frame_counter += frame_step
            frame_time = frame_counter
        frame_name = get_data_filename(time_ms=math.ceil(frame_counter)*FRAME_STEP_MS, 
                                       format="jpg")
        frame_path = join(data_directory, frame_name)
        generate_frame(in_filename=video_filepath, 
                       out_path=frame_path, time=frame_time)

### TRANSCRIPTION FUNCTIONS ###
        
def generate_transcript_for_frame(audio_frame:int) -> str:
    transcription = ""
    try:
        tmp_audio_file = join(TMP_DIR, f'{uuid.uuid4().hex}.mp3') 
        audio_frame.export(tmp_audio_file, format="mp3")
        file = open(tmp_audio_file, "rb")
        transcription = ai_client.audio.transcriptions.create(
            file=file,
            model=TRANSCRIPTION_MODEL,
            response_format="text"
        )

    except Exception as e:
        print(f"Transcript generation failed: {e}")
    finally:
        os.remove(tmp_audio_file)
    return transcription

def generate_transcript(video_filepath:str, data_directory:str):
    audio_data = AudioSegment.from_file(video_filepath)
    audio_duration = len(audio_data)
    frame_counter = 0
    print(f'AUDIO DURATION: {audio_duration}')
    while frame_counter < audio_duration:
        current_audio_frame = audio_data[frame_counter:frame_counter+FRAME_STEP_MS]
        frame_counter += FRAME_STEP_MS
        transcription = generate_transcript_for_frame(audio_frame=current_audio_frame)
        data_filename = get_data_filename(frame_counter, "txt")
        data_filepath = join(data_directory, data_filename)
        with open(data_filepath, "a") as f:
            f.write(transcription)

### MAIN ###

def get_video_files_to_process() -> list:
    video_files = [f for f in listdir(VIDEO_FILES_DIR) 
                   if isfile(join(VIDEO_FILES_DIR, f))]
    return video_files

def extract_data_from_video(video_filename:str):
    video_filepath = join(VIDEO_FILES_DIR, video_filename)
    data_directory = generate_data_directory(postfix=video_filename)
    generate_frames(video_filepath=video_filepath, data_directory=data_directory)
    generate_transcript(video_filepath=video_filepath, data_directory=data_directory)

def extract_data():
    create_tmp_dir()
    video_files = get_video_files_to_process()
    for video_filename in video_files:
        extract_data_from_video(video_filename=video_filename)

extract_data()
