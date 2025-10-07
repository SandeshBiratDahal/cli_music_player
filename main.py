from pytubefix import YouTube
import sys, pygame as pg, os
from yt_dlp import YoutubeDL
import imageio_ffmpeg as ffmpeg, subprocess

pg.mixer.init()

class App:
    def __init__(self, songs_storage: str, data_file: str = "") -> None:
        self.currently_playing: str | None = None
        self.songs: list[str] = []
        self.downloadable_songs: list[str] = []
        self.songs_storage = songs_storage
        self.data_file = data_file
    
    def start(self):
        self.update_songs_list()

    def update_songs_list(self):
        self.songs = [song.name for song in os.scandir(self.songs_storage) if song.is_file()]

    def download(self, url: str):
        yt = YouTube(url) 
        ys = yt.streams.filter(only_audio=True).get_audio_only()
        if ys: 
            file = ys.download(f"{self.songs_storage}/")
            if type(file) == str:
                base, ext = os.path.splitext(file)
                exe = ffmpeg.get_ffmpeg_exe()
                subprocess.run([exe, "-v", "quiet", "-i", file, base + ".mp3"])
                os.remove(file)
    
    def search_youtube(self, query: str, max_results=5):
        ydl_opts = {
            'quiet': True,
            'extract_flat': True,  # don't download, just get info
            'skip_download': True
        }
        with YoutubeDL(ydl_opts) as ydl: #type: ignore
            search_results = ydl.extract_info(f"ytsearch{max_results}:{query}", download=False)
        return search_results.get("entries")

    def play(self, index: int = 0):
        pg.mixer.music.load(f"{self.songs_storage}/" + self.songs[index])
        pg.mixer.music.play()
        self.currently_playing = self.songs[index]

    def stop(self):
        pg.mixer.music.stop()

def seconds_to_hrs(seconds: int | float):
    s = int(seconds % 60)
    seconds = seconds / 60
    m = int(seconds % 60)
    seconds = seconds / 60
    h = int(seconds % 60)
    return f"{"0" + str(h) if len(str(h)) == 1 else str(h)}:{"0" + str(m) if len(str(m)) == 1 else str(m)}:{"0" + str(s) if len(str(s)) == 1 else str(s)}"

def main():
    app = App("downloads")
    app.start()

    while True:
        x = input("- ")
        if x == "": x = "x x"
        command = x.split()[0]
        args = x.split()[1:]

        if command == "exit": sys.exit()

        elif command == "cls": os.system("cls")

        elif command == "search":
            results = app.search_youtube(" ".join(args))
            if results:
                for i, result in enumerate(results):
                    print(f"{i + 1}. {result.get("title")}  ---{result.get("channel")} ({seconds_to_hrs(result.get("duration"))})")
                    app.downloadable_songs.append(result.get('url'))

        elif command == "download": 
            app.download(app.downloadable_songs[int(args[0]) - 1])
            app.update_songs_list()
            print("Successfully downloaded the audio!!")

        elif command == "ls":
            for i, name in enumerate(app.songs): print(f"{i + 1}. {name}")

        elif command == "play":
            app.play(int(args[0]) - 1)
        
        elif command == "stop":
            app.stop()

if __name__ == "__main__":
    main()