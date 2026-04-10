import signal
import argparse
from pathlib import Path
import sys
from typing import Generator, TYPE_CHECKING
from huggingface_hub import hf_hub_download
from kokoro import model
from loguru import logger

languages = [
    "a",  # American English
    "b",  # British English
    "h",  # Hindi
    "e",  # Spanish
    "f",  # French
    "i",  # Italian
    "p",  # Brazilian Portuguese
    "j",  # Japanese
    "z",  # Mandarin Chinese
]

if TYPE_CHECKING:
    from kokoro import KPipeline

# Global flag to stop audio
stop_audio = False

def generate_audio(
    text: str, kokoro_language: str, voice: str, speed=1, device=None, model_name:str|None = "hexgrad/Kokoro-82M"
) -> Generator["KPipeline.Result", None, None]:
    from kokoro import KPipeline, KModel
    
    pipeline = KPipeline(lang_code=kokoro_language, device=device, repo_id=model_name)
    yield from pipeline(text, voice=voice, speed=speed, split_pattern=r"\n+")


def generate_and_play_audio(
    text: str, kokoro_language: str, voice: str, speed=1, device=None, model_name:str|None = "hexgrad/Kokoro-82M"
) -> None:
    import sounddevice as sd

    for result in generate_audio(
        text, kokoro_language=kokoro_language, voice=voice, speed=speed, device=device, model_name=model_name
    ):
        if stop_audio:
            print("Stopping audio playback.")
            break

        logger.debug(result.phonemes)
        if result.audio is None:
            continue

        sd.play(result.audio, 24000)
        sd.wait()

        if stop_audio:
            print("Stopping audio playback.")
            break

def handle_ctrl_c(signum: int, frame: any) -> None:
    global stop_audio
    print("\nCtrl+C detected, stopping...")
    stop_audio = True
    sys.exit(0)

# Register the signal handler for SIGINT (Ctrl+C)
signal.signal(signal.SIGINT, handle_ctrl_c)


# TODO: 
# 0. Add option to play sound directly via PLAY_COMMAND instead of using sounddevice. This is important for proper integration with speech-dispatcher's sd_generic, which relies on the module not printing anything to stdout and instead sending audio data directly to the PLAY_COMMAND-specified output.
# 0.1 Restore the option to save to a WAV file, which is useful for debugging and also for users who want to generate audio files instead of playing them directly.
# 1. Pre-cache model
# if model_name is not None:
#     model = KModel(repo_id=model_name).to(device).eval()

#     if not model:
#         model = hf_hub_download(repo_id=model_name, filename=KModel.MODEL_NAMES[model_name])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-m",
        "--voice",
        default="af_heart",
        help="Voice to use",
    )
    parser.add_argument(
        "-l",
        "--language",
        help="Language to use (defaults to the one corresponding to the voice)",
        choices=languages,
    )
    # parser.add_argument(
    #     "-o",
    #     "--output-file",
    #     "--output_file",
    #     type=Path,
    #     help="Path to output WAV file",
    #     # required=True,
    # )

    parser.add_argument(
        "-i",
        "--input-file",
        "--input_file",
        type=Path,
        help="Path to input text file (default: stdin)",
    )

    parser.add_argument(
        "-t",
        "--text",
        help="Text to use instead of reading from stdin",
    )
    parser.add_argument(
        "-s",
        "--speed",
        type=float,
        default=1.0,
        help="Speech speed multiplier (1.0 = normal, 1.5 = faster)",
    )
    parser.add_argument(
        "--ssip-rate",
        type=int,
        default=None,
        help=(
            "speech-dispatcher SSIP rate in -100..100. "
            "Mapped to --speed in 0.5..1.5. Overrides --speed when set. "
            "Intended for use from a speech-dispatcher sd_generic module config."
        ),
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print DEBUG messages to console",
    )

    parser.add_argument(
        "--device",
        default=None,
        choices=["cuda", "cpu"],
        help="Speech synthesis device to use (default: auto detect)",
    )


    args = parser.parse_args()
    if args.debug:
        logger.level("DEBUG")
    logger.debug(args)

    # speech-dispatcher's sd_generic passes an integer rate in -100..100.
    # Map linearly onto kokoro-sd's speed multiplier 0.5..1.5.
    if args.ssip_rate is not None:
        clamped = max(-100, min(100, args.ssip_rate))
        speed = 1.0 + clamped * 0.005
    else:
        speed = args.speed

    lang = args.language or args.voice[0]

    if args.text is not None and args.input_file is not None:
        raise Exception("You cannot specify both 'text' and 'input_file'")
    elif args.input_file:
        file: Path = args.input_file
        text = file.read_text()
    elif args.text:
        text = args.text
    else:
        # Only show the interactive prompt when a human is typing at us.
        # When stdin is piped (e.g. from speech-dispatcher's sd_generic),
        # printing to stdout is noise at best and can confuse callers.
        if sys.stdin.isatty():
            print("Enter text to be read out loud here. Press Ctrl+D when done typing to start generating speech:", flush=True)
        text = sys.stdin.read()

    logger.debug(f"Input text: {text!r}")

    if not args.voice.startswith(lang):
        logger.warning(f"Voice {args.voice} is not made for language {lang}")

    generate_and_play_audio(
            text=text,
            kokoro_language=lang,
            voice=args.voice,
            speed=speed,
            device=args.device,
        )

    # if args.output_file is None:
    #     return
    
    # out_file: Path = args.output_file
    # if not out_file.suffix == ".wav":
    #     logger.warning("The output file name should end with .wav")

    # generate_and_save_audio(
    #     output_file=out_file,
    #     text=text,
    #     kokoro_language=lang,
    #     voice=args.voice,
    #     speed=args.speed,
    # )