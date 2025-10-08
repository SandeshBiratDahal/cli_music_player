from pytubefix import YouTube
import sys
import pygame as pg
import os
from yt_dlp import YoutubeDL
import imageio_ffmpeg as ffmpeg
import subprocess
from threading import Thread
import random

pg.mixer.init()

class App:
    def __init__(self, songs_storage: str, data_file: str = "") -> None:
        self.currently_playing: str | None = None
        self.songs: list[str] = []
        self.downloadable_songs: list[str] = []
        self.songs_storage = songs_storage
        self.data_file = data_file
        self.currently_playing_index = -1
        self.playlists: dict[str, list[str]] = {}
        self.current_playlist = "all"
        self.auto_playing = False
        self.thread = Thread(target=self.__check_music_playing, daemon=True)
        self.stop_thread = False
    
    def start(self):
        self.update_songs_list()
        self.update_playlists_list()

    def update_songs_list(self):
        self.songs = [song.name for song in os.scandir(self.songs_storage) if song.is_file()]

    def update_playlists_list(self):
        if self.data_file:
            try:
                with open(self.data_file, "r") as myfile: self.playlists = eval(myfile.read())
            except FileNotFoundError:
                os.makedirs("data")
                with open(self.data_file, "w") as myfile: myfile.write("{}")
        self.playlists["all"] = self.songs.copy()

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
        pg.mixer.music.load(f"{self.songs_storage}/" + self.playlists[self.current_playlist][index])
        pg.mixer.music.play()
        self.currently_playing = self.songs[index]
        self.currently_playing_index = index

    def stop(self):
        pg.mixer.music.stop()
        self.currently_playing = None
        self.currently_playing_index = -1
        self.auto_playing = False

    def start_autoplay(self):
        if not self.thread.is_alive(): self.thread.start()
        else: self.play(self.currently_playing_index)

    def __check_music_playing(self):
        while True:
            if self.stop_thread: break
            if not pg.mixer.music.get_busy() and self.auto_playing:
                self.play(self.currently_playing_index)
                self.currently_playing_index += 1

    @staticmethod
    def remove_dups(array: list[str]):
        new_array = []
        for item in array:
            if item not in new_array: new_array.append(item)
        return new_array

def seconds_to_hrs(seconds: int | float):
    s = int(seconds % 60)
    seconds = seconds / 60
    m = int(seconds % 60)
    seconds = seconds / 60
    h = int(seconds % 60)
    return f"{"0" + str(h) if len(str(h)) == 1 else str(h)}:{"0" + str(m) if len(str(m)) == 1 else str(m)}:{"0" + str(s) if len(str(s)) == 1 else str(s)}"

def main():
    app = App("downloads", "data/playlists.cmp")
    app.start()

    while True:
        x = input("- ")
        if x == "": x = "x x"
        command = x.split()[0]
        args = x.split()[1:]

        if command == "exit": 
            app.stop_thread = True
            sys.exit()

        elif command == "cls": os.system("cls")

        elif command == "search":
            results = app.search_youtube(" ".join(args))
            if results:
                for i, result in enumerate(results):
                    print(f"{i + 1}. {result.get("title")}  ---{result.get("channel")} ({seconds_to_hrs(result.get("duration"))})")
                    app.downloadable_songs.append(result.get('url'))

        elif command == "download": 
            print("Downloading...")
            app.download(app.downloadable_songs[int(args[0]) - 1])
            app.update_songs_list()
            print("Successfully downloaded the audio!!")

        elif command == "ls":
            if len(args) == 0:
                for i, name in enumerate(app.songs): print(f"{i + 1}. {name}")
            else:
                if args[0] == "playlist" and len(args) == 1:
                    i = 0
                    for name, songs in app.playlists.items():
                        print(f"{i + 1}. {name}")
                        i += 1
                elif args[0] == "playlist" or args[0] == ".":
                    if args[0] == ".": args.append(app.current_playlist)
                    print(f"----{args[1]}----")
                    for i, song in enumerate(app.playlists[args[1]]):
                        print(f"{i + 1}. {song}")

        elif command == "play":
            if app.auto_playing:
                print("Can't play manually when it is autoplaying!! Type 'stop' to stop the autoplay.")
            else: app.play(int(args[0]) - 1)
        
        elif command == "stop":
            app.stop()
        
        elif command == "playlist":
            app.playlists[args[0]] = []
            app.current_playlist = args[0]
            print(f"Created a new playlist named {args[0]}!!")

        elif command == "loc":
            print(app.current_playlist)

        elif command == "goto":
            app.current_playlist = args[0]

        elif command == "start":
            if not len(args) and app.currently_playing_index < 0: app.currently_playing_index = 0 
            elif len(args) == 1: app.currently_playing_index = int(args[0]) - 1
            app.auto_playing = True
            app.start_autoplay()

        elif command == "shuffle":
            random.shuffle(app.playlists[app.current_playlist])
            print("Shuffled the current playlist!!")

        elif command == "add":
            print(f"Added the following songs to the playlist '{app.current_playlist}': ")
            for arg in args:
                app.playlists[app.current_playlist].append(app.songs[int(arg) - 1])
                print(f"{int(arg)}.", app.songs[int(arg) - 1])
            app.playlists[app.current_playlist] = app.remove_dups(app.playlists[app.current_playlist])

        elif command == "save":
            with open("data/playlists.cmp", "w", encoding="utf-8") as myfile:
                myfile.write(str(app.playlists))
            print("Successfully saved the changes to playlists!")

if __name__ == "__main__":
    main()