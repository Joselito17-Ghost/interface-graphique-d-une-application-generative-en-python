import customtkinter as ctk
from mido import MidiFile, MidiTrack, Message, tempo2bpm
import random
import threading
import os
from datetime import datetime
import pygame
import numpy as np
from pydub import AudioSegment
from pydub.generators import Sine
import time
import tkinter as tk

# Configuration du theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class GenerativeMusicApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configuration de la fenetre
        self.title("Generateur de Musique Generative")
        self.geometry("1000x800")
        
        # Initialiser pygame mixer pour l'audio
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        
        # Variables
        self.tempo = ctk.IntVar(value=120)
        self.scale_type = ctk.StringVar(value="majeure")
        self.complexity = ctk.DoubleVar(value=0.5)
        self.density = ctk.DoubleVar(value=0.6)
        self.harmony_level = ctk.DoubleVar(value=0.7)
        self.duration = ctk.IntVar(value=30)
        self.root_note = ctk.StringVar(value="C")
        
        self.is_generating = False
        self.is_playing = False
        self.is_paused = False
        self.current_track_index = 0
        self.generated_tracks = []
        self.current_position = 0
        self.track_length = 0
        self.update_progress_running = False
        
        self.frequency_data = [0] * 50
        self.visualizer_running = False
        
        # Gammes musicales
        self.scales = {
            'majeure': [0, 2, 4, 5, 7, 9, 11],
            'mineure': [0, 2, 3, 5, 7, 8, 10],
            'pentatonique': [0, 2, 4, 7, 9],
            'blues': [0, 3, 5, 6, 7, 10],
            'dorien': [0, 2, 3, 5, 7, 9, 10],
            'phrygien': [0, 1, 3, 5, 7, 8, 10]
        }
        
        self.notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        
        self.create_ui()
        
    def create_ui(self):
        main_scrollable = ctk.CTkScrollableFrame(self, fg_color="transparent")
        main_scrollable.pack(fill="both", expand=True, padx=20, pady=20)
        
        
        title_label = ctk.CTkLabel(
            main_scrollable, 
            text="🎵 Musique Generative", 
            font=ctk.CTkFont(size=32, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        player_frame = ctk.CTkFrame(main_scrollable)
        player_frame.pack(fill="x", padx=10, pady=10)
        
        # Titre de la piste
        self.track_title_label = ctk.CTkLabel(
            player_frame,
            text="Aucune piste chargee",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.track_title_label.pack(pady=(15, 10))
        
        # Barre de progression
        progress_frame = ctk.CTkFrame(player_frame, fg_color="transparent")
        progress_frame.pack(fill="x", padx=20, pady=10)
        
        self.time_label_start = ctk.CTkLabel(
            progress_frame,
            text="0:00",
            font=ctk.CTkFont(size=12)
        )
        self.time_label_start.pack(side="left", padx=(0, 10))
        
        self.progress_slider = ctk.CTkSlider(
            progress_frame,
            from_=0,
            to=100,
            command=self.seek_position,
            width=400
        )
        self.progress_slider.set(0)
        self.progress_slider.pack(side="left", fill="x", expand=True)
        
        self.time_label_end = ctk.CTkLabel(
            progress_frame,
            text="0:00",
            font=ctk.CTkFont(size=12)
        )
        self.time_label_end.pack(side="left", padx=(10, 0))
        
        # Controles de lecture
        controls_frame = ctk.CTkFrame(player_frame, fg_color="transparent")
        controls_frame.pack(pady=15)
        
        self.prev_btn = ctk.CTkButton(
            controls_frame,
            text="⏮",
            command=self.previous_track,
            width=60,
            height=60,
            font=ctk.CTkFont(size=24),
            fg_color="#555555",
            hover_color="#666666"
        )
        self.prev_btn.pack(side="left", padx=5)
        
        self.play_pause_btn = ctk.CTkButton(
            controls_frame,
            text="▶",
            command=self.toggle_play_pause,
            width=80,
            height=80,
            font=ctk.CTkFont(size=32),
            fg_color="#E91E63",
            hover_color="#C2185B"
        )
        self.play_pause_btn.pack(side="left", padx=10)
        
        self.stop_btn = ctk.CTkButton(
            controls_frame,
            text="⏹",
            command=self.stop_playback,
            width=60,
            height=60,
            font=ctk.CTkFont(size=24),
            fg_color="#555555",
            hover_color="#666666"
        )
        self.stop_btn.pack(side="left", padx=5)
        
        self.next_btn = ctk.CTkButton(
            controls_frame,
            text="⏭",
            command=self.next_track,
            width=60,
            height=60,
            font=ctk.CTkFont(size=24),
            fg_color="#555555",
            hover_color="#666666"
        )
        self.next_btn.pack(side="left", padx=5)
        
        # Volume
        volume_frame = ctk.CTkFrame(player_frame, fg_color="transparent")
        volume_frame.pack(pady=10)
        
        ctk.CTkLabel(
            volume_frame,
            text="🔊",
            font=ctk.CTkFont(size=20)
        ).pack(side="left", padx=(0, 10))
        
        self.volume_slider = ctk.CTkSlider(
            volume_frame,
            from_=0,
            to=100,
            command=self.change_volume,
            width=200
        )
        self.volume_slider.set(70)
        self.volume_slider.pack(side="left")
        
        self.volume_label = ctk.CTkLabel(
            volume_frame,
            text="70%",
            font=ctk.CTkFont(size=12),
            width=40
        )
        self.volume_label.pack(side="left", padx=(10, 0))
        
        visualizer_frame = ctk.CTkFrame(player_frame, height=120)
        visualizer_frame.pack(fill="x", padx=20, pady=(10, 15))
        visualizer_frame.pack_propagate(False)
        
        self.visualizer_canvas = tk.Canvas(
            visualizer_frame,
            bg="#1a1a1a",
            highlightthickness=0,
            height=120
        )
        self.visualizer_canvas.pack(fill="both", expand=True, padx=5, pady=5)
        
       
        controls_frame = ctk.CTkFrame(main_scrollable)
        controls_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
     
        self.create_section(controls_frame, "Parametres Musicaux", 0)
        
        # Note de base
        note_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        note_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=10)
        
        ctk.CTkLabel(note_frame, text="Note de base:", font=ctk.CTkFont(size=14)).pack(side="left", padx=(0, 10))
        note_menu = ctk.CTkOptionMenu(
            note_frame,
            variable=self.root_note,
            values=self.notes,
            width=100
        )
        note_menu.pack(side="left")
        
        # Gamme
        scale_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        scale_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=10)
        
        ctk.CTkLabel(scale_frame, text="Gamme:", font=ctk.CTkFont(size=14)).pack(side="left", padx=(0, 10))
        scale_menu = ctk.CTkOptionMenu(
            scale_frame,
            variable=self.scale_type,
            values=list(self.scales.keys()),
            width=150
        )
        scale_menu.pack(side="left")
        
        # Tempo
        self.create_slider(controls_frame, "Tempo (BPM)", self.tempo, 60, 180, 3)
        
        # Duree
        self.create_slider(controls_frame, "Duree (secondes)", self.duration, 10, 120, 4)
        
        # Section Parametres Generatifs
        self.create_section(controls_frame, "Parametres Generatifs", 5)
        
        # Complexite
        self.create_slider(controls_frame, "Complexite Melodique", self.complexity, 0, 1, 6, is_float=True)
        
        # Densite
        self.create_slider(controls_frame, "Densite des Notes", self.density, 0, 1, 7, is_float=True)
        
        # Harmonie
        self.create_slider(controls_frame, "Niveau d'Harmonie", self.harmony_level, 0, 1, 8, is_float=True)
        
        # Frame pour les boutons
        button_frame = ctk.CTkFrame(main_scrollable, fg_color="transparent")
        button_frame.pack(pady=10)
        
        # Bouton Generer
        self.generate_btn = ctk.CTkButton(
            button_frame,
            text="Generer la Musique",
            command=self.generate_music,
            width=200,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#E91E63",
            hover_color="#C2185B"
        )
        self.generate_btn.pack(side="left", padx=10)
        
        # Label de statut
        self.status_label = ctk.CTkLabel(
            main_scrollable,
            text="Pret a generer",
            font=ctk.CTkFont(size=14),
            text_color="#888888"
        )
        self.status_label.pack(pady=5)
    
    def draw_frequency_curves(self):
        if not self.visualizer_running:
            return
        
        try:
            canvas_width = self.visualizer_canvas.winfo_width()
            canvas_height = self.visualizer_canvas.winfo_height()
            
            if canvas_width <= 1 or canvas_height <= 1:
                self.after(50, self.draw_frequency_curves)
                return
            
            
            self.visualizer_canvas.delete("all")
            
            
            if self.is_playing and not self.is_paused:
               
                for i in range(len(self.frequency_data)):
                    target = random.uniform(0.2, 1.0) if random.random() > 0.3 else random.uniform(0, 0.3)
                    self.frequency_data[i] = self.frequency_data[i] * 0.7 + target * 0.3
            else:
                
                for i in range(len(self.frequency_data)):
                    self.frequency_data[i] *= 0.9
            
            # Dessiner la grille de fond
            for i in range(0, canvas_height, 20):
                self.visualizer_canvas.create_line(
                    0, i, canvas_width, i,
                    fill="#2a2a2a", width=1
                )
            
            # Dessiner les courbes de frequence
            num_points = len(self.frequency_data)
            points = []
            
            for i in range(num_points):
                x = (i / (num_points - 1)) * canvas_width
                y = canvas_height - (self.frequency_data[i] * canvas_height * 0.8)
                points.append((x, y))
            
            # Dessiner la courbe principale 
            if len(points) > 1:
                for i in range(len(points) - 1):
                    x1, y1 = points[i]
                    x2, y2 = points[i + 1]
                    
                    # Gradient de couleur base sur l'amplitude
                    intensity = int(self.frequency_data[i] * 255)
                    color = f"#{intensity:02x}{30:02x}{intensity//2:02x}"
                    
                    self.visualizer_canvas.create_line(
                        x1, y1, x2, y2,
                        fill="#E91E63", width=3, smooth=True
                    )
                
               
                fill_points = [(0, canvas_height)] + points + [(canvas_width, canvas_height)]
                flat_points = [coord for point in fill_points for coord in point]
                
                self.visualizer_canvas.create_polygon(
                    flat_points,
                    fill="#E91E63",
                    stipple="gray25",
                    outline=""
                )
                
                # Dessiner une courbe secondaire (effet miroir)
                mirror_points = []
                for x, y in points:
                    mirror_y = canvas_height - (canvas_height - y) * 0.3
                    mirror_points.append((x, mirror_y))
                
                for i in range(len(mirror_points) - 1):
                    x1, y1 = mirror_points[i]
                    x2, y2 = mirror_points[i + 1]
                    
                    self.visualizer_canvas.create_line(
                        x1, y1, x2, y2,
                        fill="#FF4081", width=2, smooth=True
                    )
            
            # Continuer l'animation
            self.after(50, self.draw_frequency_curves)
            
        except Exception as e:
            print(f"Erreur visualiseur: {e}")
            self.after(50, self.draw_frequency_curves)
    
    def start_visualizer(self):
        if not self.visualizer_running:
            self.visualizer_running = True
            self.draw_frequency_curves()
    
    def stop_visualizer(self):
        self.visualizer_running = False
        self.frequency_data = [0] * 50
        
    def toggle_play_pause(self):
        if not self.generated_tracks:
            self.status_label.configure(text="Aucune piste a lire", text_color="#FFA726")
            return
        
        if self.is_playing:
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.is_paused = False
                self.play_pause_btn.configure(text="⏸")
                self.start_progress_update()
                self.start_visualizer()
            else:
                pygame.mixer.music.pause()
                self.is_paused = True
                self.play_pause_btn.configure(text="▶")
        else:
            self.play_track(self.current_track_index)
    
    def play_track(self, index):
        if 0 <= index < len(self.generated_tracks):
            self.current_track_index = index
            track_path = self.generated_tracks[index]
            
            try:
                self.current_position = 0
                self.update_progress_running = False
                
                # Convertir MIDI en WAV pour la lecture
                wav_path = track_path.replace('.mid', '.wav')
                if not os.path.exists(wav_path):
                    self.midi_to_wav(track_path, wav_path)
                
                pygame.mixer.music.load(wav_path)
                pygame.mixer.music.play()
                
                self.is_playing = True
                self.is_paused = False
                self.play_pause_btn.configure(text="⏸")
                
               
                sound = AudioSegment.from_wav(wav_path)
                self.track_length = len(sound) / 1000.0  # en secondes
                
                self.track_title_label.configure(text=f"Piste {index + 1}/{len(self.generated_tracks)}")
                self.time_label_end.configure(text=self.format_time(self.track_length))
                
                self.progress_slider.set(0)
                self.time_label_start.configure(text="0:00")
                
                self.start_progress_update()
                self.start_visualizer()
                
            except Exception as e:
                self.status_label.configure(text=f"Erreur de lecture: {str(e)}", text_color="#F44336")
                print(f"[v0] Erreur dans play_track: {e}")

    def stop_playback(self):
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.play_pause_btn.configure(text="▶")
        self.progress_slider.set(0)
        self.time_label_start.configure(text="0:00")
        self.update_progress_running = False
        self.stop_visualizer()
    
    def next_track(self):
        if self.generated_tracks:
            next_index = (self.current_track_index + 1) % len(self.generated_tracks)
            self.stop_playback()
            self.play_track(next_index)
    
    def previous_track(self):
        if self.generated_tracks:
            prev_index = (self.current_track_index - 1) % len(self.generated_tracks)
            self.stop_playback()
            self.play_track(prev_index)
    
    def seek_position(self, value):
        if self.is_playing and self.track_length > 0:
            position = (float(value) / 100.0) * self.track_length
            pygame.mixer.music.set_pos(position)
    
    def change_volume(self, value):
        volume = float(value) / 100.0
        pygame.mixer.music.set_volume(volume)
        self.volume_label.configure(text=f"{int(value)}%")
    
    def start_progress_update(self):
        if not self.update_progress_running:
            self.update_progress_running = True
            self.update_progress()
    
    def update_progress(self):
        if self.is_playing and not self.is_paused and self.update_progress_running:
            try:
                if pygame.mixer.music.get_busy():
                    # Estimer la position actuelle
                    self.current_position += 0.1
                    if self.current_position > self.track_length:
                        self.current_position = self.track_length
                    
                    progress = (self.current_position / self.track_length) * 100 if self.track_length > 0 else 0
                    self.progress_slider.set(progress)
                    self.time_label_start.configure(text=self.format_time(self.current_position))
                    
                    self.after(100, self.update_progress)
                else:
                    self.current_position = 0
                    self.update_progress_running = False
                    self.is_playing = False
                    self.play_pause_btn.configure(text="▶")
                    
                    
                    if len(self.generated_tracks) > 1:
                        self.after(500, self.next_track)
            except Exception as e:
                print(f"[v0] Erreur dans update_progress: {e}")
                self.update_progress_running = False
        else:
            self.update_progress_running = False

    def format_time(self, seconds):
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}:{secs:02d}"
    
    def midi_to_wav(self, midi_path, wav_path):
       
        midi = MidiFile(midi_path)
        
        
        audio = AudioSegment.silent(duration=self.duration.get() * 1000)
        
        
        def midi_to_freq(note):
            return 440.0 * (2.0 ** ((note - 69) / 12.0))
        
        # Traiter chaque piste
        for track in midi.tracks:
            time_ms = 0
            for msg in track:
                time_ms += msg.time * 0.5  # Approximation
                
                if msg.type == 'note_on' and msg.velocity > 0:
                    freq = midi_to_freq(msg.note)
                    duration_ms = 500  
                    
                    # Generer le son
                    tone = Sine(freq).to_audio_segment(duration=duration_ms)
                    tone = tone - 20  
                    
                    # Superposer le son
                    audio = audio.overlay(tone, position=int(time_ms))
        
        # Exporter
        audio.export(wav_path, format="wav")
    
    def create_section(self, parent, title, row):
        section_label = ctk.CTkLabel(
            parent,
            text=title,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#E91E63"
        )
        section_label.grid(row=row, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 10))
        
    def create_slider(self, parent, label, variable, from_, to, row, is_float=False):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=0, columnspan=2, sticky="ew", padx=20, pady=10)
        
        label_frame = ctk.CTkFrame(frame, fg_color="transparent")
        label_frame.pack(fill="x", pady=(0, 5))
        
        ctk.CTkLabel(
            label_frame,
            text=label,
            font=ctk.CTkFont(size=14)
        ).pack(side="left")
        
        value_label = ctk.CTkLabel(
            label_frame,
            text=f"{variable.get():.2f}" if is_float else f"{variable.get()}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#E91E63"
        )
        value_label.pack(side="right")
        
        slider = ctk.CTkSlider(
            frame,
            from_=from_,
            to=to,
            variable=variable,
            command=lambda v: value_label.configure(
                text=f"{v:.2f}" if is_float else f"{int(v)}"
            )
        )
        slider.pack(fill="x")
        
    def get_scale_notes(self, root_note, scale_type, octave=4):
        root_midi = 60 + self.notes.index(root_note) + (octave - 4) * 12
        scale_intervals = self.scales[scale_type]
        return [root_midi + interval for interval in scale_intervals]
    
   
    def generate_music(self):
        if self.is_generating:
            return
        
        self.is_generating = True
        self.generate_btn.configure(state="disabled", text="Generation...")
        
        thread = threading.Thread(target=self.generate_music_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = GenerativeMusicApp()
    app.mainloop()
