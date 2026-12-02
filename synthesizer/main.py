"""
main.py

pygame / pygame_gui front end for the voice synthesizer. This file owns the
window/UI layout, event loop, and audio playback (via sounddevice). All
parameter state (pitch, gender, vowel, effects, persistence) is delegated to params.py.
"""

import sys
import traceback

import sounddevice as sd
import pygame
import pygame_gui
from pygame import Rect

import synthesizer
import params
import plotter

sys.dont_write_bytecode = True


SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 700


class VoiceSynthGUI:
    def __init__(self):
        # NOTE: pygame.mixer is intentionally NOT initialized here.
        # All audio playback in this app goes through `sounddevice` (sd.play),
        # not pygame.mixer. Initializing pygame.mixer as well makes SDL grab
        # the system audio device, which on most systems then blocks/conflicts
        # with sounddevice (PortAudio) trying to open the same device.
        # pygame.init() still initializes everything else the GUI needs
        # (display, font, events).
        pygame.init()

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Voice Synthesizer")

        self.clock = pygame.time.Clock()
        self.manager = pygame_gui.UIManager((SCREEN_WIDTH, SCREEN_HEIGHT))

        self.params = params.parameter_manager

        self.player_window = None
        self._player_status_label = None
        self.current_sound = False

        self.title_font = pygame.font.SysFont("cambria", 36)
        self.font = pygame.font.SysFont("cambria", 22)

        self.build_main_menu()

        self.running = True

    def build_main_menu(self):
        self.main_buttons = {}
        button_specs = [
            ("Select Vowel", 20, self.open_vowel_window),
            ("Trait", 150, self.open_trait_window),
            ("Pitch", 280, self.open_pitch_window),
            ("Effects", 410, self.open_effects_window),
            ("Play", 540, self.open_player_window),
            ("Info", 670, self.open_info_window),
        ]

        for label, x, callback in button_specs:
            button = pygame_gui.elements.UIButton(
                relative_rect=Rect((x, 70), (110, 45)),
                text=label,
                manager=self.manager,
                command=callback,
            )
            self.main_buttons[label] = button

        self.status_label = pygame_gui.elements.UILabel(
            relative_rect=Rect((20, 130), (860, 30)),
            text = self.params.status_text(),
            manager=self.manager,
        )

    def update_status(self):
        """sets text to current settings"""
        if hasattr(self, "status_label"):
            self.status_label.set_text(self.params.status_text())

    def bottom_window_rect(self, width, height):
        return Rect(
            (SCREEN_WIDTH // 2 - width // 2, SCREEN_HEIGHT - height - 35),
            (width, height),
        )


# pitch
    
    def open_pitch_window(self):

        self.close_window(self.player_window)
        pitch_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(400, 220),
            window_display_title="Pitch",
            manager=self.manager,
        )
        self._current_window = pitch_window

        label = pygame_gui.elements.UILabel(
            relative_rect=Rect((20, 20), (200, 30)),
            text="Enter pitch (f0):",
            manager=self.manager,
            container=pitch_window,
        )

        pitch_input = pygame_gui.elements.UITextEntryLine(
            relative_rect=Rect((20, 60), (220, 40)),
            manager=self.manager,
            container=pitch_window,
        )
        pitch_input.set_text(str(self.params.f0))

        def apply_pitch(*_):
            try:
                self.params.set_pitch(pitch_input.get_text())
                self.update_status()
            except Exception:
                pitch_input.set_text(str(self.params.f0))
            finally:
                pitch_window.kill()

        def close_pitch(*_):
            pitch_window.kill()

        apply_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((20, 120), (120, 40)),
            text="Apply",
            manager=self.manager,
            container=pitch_window,
            command=apply_pitch,
        )

        close_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((160, 120), (120, 40)),
            text="Close",
            manager=self.manager,
            container=pitch_window,
            command=close_pitch,
        )


# trait

    def open_trait_window(self):
        self.close_window(self.player_window)
        

        trait_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(400, 220),
            window_display_title="Select Trait",
            manager=self.manager,
        )

        self._current_window = trait_window

        label = pygame_gui.elements.UILabel(
            relative_rect=Rect((20, 20), (200, 30)),
            text="Choose trait:",
            manager=self.manager,
            container=trait_window,
        )

        male_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((20, 60), (150, 40)),
            text="Male",
            manager=self.manager,
            container=trait_window,
            command= self.create_trait_command("male"),
        )
        female_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((190, 60), (150, 40)),
            text="Female",
            manager=self.manager,
            container=trait_window,
            command= self.create_trait_command("female"),
        )

        close_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((180, 120), (140, 40)),
            text="Close",
            manager=self.manager,
            container=trait_window,
            command=trait_window.kill,
        )

    def set_trait(self, gender):
        """sets gender and updates status"""
        self.params.set_gender(gender)
        self.update_status()

    def create_trait_command(self, gender):
        """separates creation of buttons/ clicking on the trait button and execution of the command"""
        def button_command():
            self.set_trait(gender)
        return button_command


# vowel

    def open_vowel_window(self):
        self.close_window(self.player_window)
        
        vowel_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(500, 400),
            window_display_title="Select Vowel",
            manager=self.manager,
        )
        self._current_window = vowel_window

        vowels = ["A", "E", "I", "O", "U"]
        buttons = []
        x_positions = [20, 120, 220, 320, 420]

        for index, vowel in enumerate(vowels):
            btn = pygame_gui.elements.UIButton(
                relative_rect=Rect((x_positions[index], 60), (80, 40)),
                text=vowel,
                manager=self.manager,
                container=vowel_window,
                command=self.create_vowel_command(vowel)
            )
            buttons.append(btn)

            close_button = pygame_gui.elements.UIButton(
                relative_rect=Rect((180, 120), (140, 40)),
                text="Close",
                manager=self.manager,
                container=vowel_window,
                command=vowel_window.kill,
            )


    def create_vowel_command(self, vowel):
        """extra definition so that 1. no button clicks are inserted and 2. so that apply_vowel is called once per button click (not when the buttons are cerated)"""
        def button_command():
            self.apply_vowel(vowel)
        return button_command
    
    def apply_vowel(self, v):
        """saves the selected vowel into json file"""

        self.params.set_vowel(v)
        self.update_status()


#effects

    def open_effects_window(self):

        self.close_window(self.player_window)
        effects_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(600, 430),
            window_display_title="Effects",
            manager=self.manager,
        )
        self._current_window = effects_window

        sliders = []
        effects = self.params.effects

        def build_slider(label, y, start, min_value, max_value, number_format=None):
            label_ui = pygame_gui.elements.UILabel(
                relative_rect=Rect((20, y), (180, 25)),
                text=label,
                manager=self.manager,
                container=effects_window,
            )

            slider = pygame_gui.elements.UIHorizontalSlider(
                relative_rect=Rect((210, y), (260, 25)),
                start_value=start,
                value_range=(min_value, max_value),
                manager=self.manager,
                container=effects_window,
            )
            slider._display_value = number_format if number_format else "{:.2f}"
            sliders.append((label_ui, slider))
            return slider


        
        def toggle_tremolo():
            enabled = self.params.toggle_tremolo()
            tremolo_toggle.set_text("Disable Tremolo" if enabled else "Enable Tremolo")
            
            if enabled is True:
                rate_slider.enable()
                depth_slider.enable()

            elif enabled is False:
                rate_slider.disable()
                depth_slider.disable()

        def apply_effects(*_):
            self.params.set_effects({
                "tremolo_enabled": self.params.settings.get("effects").get("tremolo_enabled"),
                "gain": float(gain_slider.current_value),
                "noise_level": float(noise_slider.current_value),
                "tremolo_rate": float(rate_slider.current_value),
                "tremolo_depth": float(depth_slider.current_value),
            })

            self.update_status()
            effects_window.kill()

        def close_effects(*_):
            effects_window.kill()

        tremolo_toggle = pygame_gui.elements.UIButton(
            relative_rect=Rect((20, 130), (160, 40)),
            text="Enable Tremolo" if not effects.get("tremolo_enabled", False) else "Disable Tremolo",
            manager=self.manager,
            container=effects_window,
            command=toggle_tremolo,
        )

        gain_slider = build_slider("Gain", 40, effects.get("gain", 1.0), 0.5, 2.0,)
        noise_slider = build_slider("Noise", 80, effects.get("noise_level", 0.0), 0.0, 1.0)
        rate_slider = build_slider("Tremolo Rate", 190, effects.get("tremolo_rate", 5.0), 0.0, 10.0)
        depth_slider = build_slider("Tremolo Depth", 230, effects.get("tremolo_depth", 12.0), 0.0, 100.0)

        if not effects.get("tremolo_enabled", False):
            rate_slider.disable()
            depth_slider.disable()

        apply_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((20, 300), (120, 40)),
            text="Apply",
            manager=self.manager,
            container=effects_window,
            command=apply_effects,
        )
        close_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((160, 300), (120, 40)),
            text="Close",
            manager=self.manager,
            container=effects_window,
            command=close_effects,
        )

#info

    def open_info_window(self):
        self.close_window(self.player_window)
        info_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(500, 500),
            window_display_title="Information",
            manager=self.manager,
        )

        content = (
            "<b>Voice Synthesizer</b><br><br>"
            "Use the menu buttons to pick a vowel, trait, pitch, and effects.<br>"
            "The player window will generate and loop the current voice output.<br><br>"

            "<b>Vowels</b><br>"
            "Vowels are speech sound produced with minimal to no constrictions in the vocal tract. <br>"
            "This means that the airflow is mostly open, unlike with consonants, that have conscricted airflow, <br>"
            "such as by closing the lips (m sound) or teeth (sh or t sounds)"
            " Different languages will have different vowels and different ways of pronouncing them. In this program," \
            " there will only be English vowels. This program only has" \
            " 5 different vowel presets but for a comprehensive overview, check out: "
            " https://dictionary.cambridge.org/help/phonetics.html"
            "<br><br>"
            "Vowels can be differentiated through their formants." \
            "Formants are harmonics that are more amplified by the current vocal tract shape." \
            "Vowels, but also accents are differentiated through formants. In this program, you can" \
            "select which vowel to synthesize.<br><br>"
            
            "<b>Trait/Gender</b><br>"
            "Masculine and feminine voices usually have different formants and bandwidths that help tell them apart."
            " These can be selected in the \"Trait\" window. However, formants"
            " and bandwidths can be different for different people and accents" \
            ", as vocal tract length and head size play a large role in the timbre and specific tone of " \
            "a speech signal.<br><br>"

            
            "<b>Voice Pitch</b><br>"
            "Refers to the frequency of the voice. Changing this will make the voice sound higher or deeper. <br><br>"

            
            "<b>Effects</b><br>"
            "<i>Gain</i> <br>"
            "This is the volume of the voice <br>" \
            "<i>Noise</i> <br>"
            "This adds some degree of randomness to the speech signal to make it sound more natural. Too much noise <br>" \
            "completely destorys the speech signal.<br>" \
            "<i>Tremolo</i> <br>" \
            "To enable tremolo, make sure the button is displaying \"Disable Tremolo\". Tremolo refers to the amplitude modulation<br> " \
            "that naturally occurs in a speech sound, also described as trembling. This helps the voice sound a bit more natural and is used to add intense emotion in singing.<br> " \
            "\"Tremolo Rate\" refers to the amount of tremolo, so a high tremolo rate will give a shakier voice. \"Tremolo Depth\" refers to<br> " \
            "how much the tremolo deviates from the original pitch.<br><br>"
            "<b>Player Window</b><br>" \
            "Click on the Play button to loop the synthesized sound. To the right of the player controls, there are graphs of the synthesized sound. <br>" \
            "<b>Time domain</b><br>" \
            "The graph of the time domain shows the changes in the sound wave over time. The graph displays the time from 0 to 0.2 seconds.<br>" \
            "<b>Spectrogram</b><br>" \
            "Another graph that shows the change in the magnitude of a frequency over time." \
            "<b>Spectral envelope</b><br>" \
            "Graph in the frequency domain that shows how much of a a frequency makes up a signal."
        )

        pygame_gui.elements.UITextBox(
            html_text=content,
            relative_rect=Rect((20, 20), (460, 350)),
            manager=self.manager,
            container=info_window,
        )

        close_button = pygame_gui.elements.UIButton(
            relative_rect=Rect((200, 400), (120, 40)),
            text="Close",
            manager=self.manager,
            container=info_window,
            command=info_window.kill,
        )


#player

    def open_player_window(self):
        self.close_window(self.player_window)

        player_window = pygame_gui.elements.UIWindow(
            self.bottom_window_rect(900, 600),
            window_display_title="Player",
            manager=self.manager,
        )
        self.player_window = player_window

        def generate_audio_array():
            data = synthesizer.generate_speech(self.params.synth_kwargs())
            import soundfile as sf
            name ="output_test2.wav"
            sf.write(name, data, synthesizer.SAMPLE_RATE)

            return data

        def play_audio(*_):
            status_label.set_text("Generating audio...")
            sd.stop()
            try:
                audio_data = generate_audio_array()
                sd.play(audio_data, synthesizer.SAMPLE_RATE, loop=True)
            except Exception as exc:
                # Print the real error to the console instead of hiding it.
                traceback.print_exc()
                status_label.set_text(f"Generation failed: {exc}")
                return

            self.current_sound = True
            status_label.set_text("Playing looped output")


        def stop_audio(*_):
            if self.current_sound is not None:
                sd.stop()
                self.current_sound = None
            status_label.set_text("Stopped")

        def close_player(*_):
            stop_audio()
            player_window.kill()
            self.player_window = None

        graph_data = generate_audio_array()
        plotter.build_player_window_contents(self.manager, self.player_window, graph_data, synthesizer.SAMPLE_RATE, play_audio, stop_audio, close_player)

        status_label = pygame_gui.elements.UILabel(
            relative_rect=Rect((20, 440), (150, 30)),
            text="Stopped",
            manager=self.manager,
            container=player_window,
    )

    def close_window(self, window):
        if window is not None:
            try:
                window.kill()
                sd.stop()
            except Exception:
                pass
            self.player_window = None

#main game loop


    def run(self):
        while self.running:
            time_delta = self.clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.params.save()
                    self.running = False
                    break

                if (
                    event.type == pygame_gui.UI_WINDOW_CLOSE
                    and self.player_window is not None
                    and event.ui_element == self.player_window
                ):
                    self.close_window(self.player_window)  # user hit the window's X button



                self.manager.process_events(event)

            self.manager.update(time_delta)
            self.screen.fill("black")
            self.manager.draw_ui(self.screen)

            title = self.title_font.render("Voice Synthesizer", True, "white")
            self.screen.blit(title, (20, 15))

            pygame.display.update()

        pygame.quit()


if __name__ == "__main__":
    app = VoiceSynthGUI()
    app.run()