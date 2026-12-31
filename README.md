# Pi Image Compiler

A small desktop app that uses digits of pi to create an RGB approximation of a selected image.

## How it works

The app assigns three consecutive digits of pi to each pixel: one each for red, green, and blue. For every channel, it checks the integer multiples of that digit from 0 through 255 and uses the value closest to the original channel intensity. The output keeps the source image's dimensions and is saved as a PNG.

The digit sequence starts with the leading `3`: `3, 1, 4, 1, 5, 9…`. The first pixel uses the first three digits, and the second pixel starts with the fourth digit. A zero digit can only produce a channel value of zero.

## Requirements

- Python 3.10 or newer
- Pillow 10 or newer

## Run from source

On Windows, open PowerShell in the project folder and run:

```powershell
py -m pip install -r requirements.txt
py pi_image_compiler.py
```

On macOS or Linux, use `python3` instead of `py`:

```bash
python3 -m pip install -r requirements.txt
python3 pi_image_compiler.py
```

Choose an image, select **Generate PNG…**, and choose where to save the result. Large images require many digits of pi and may take longer to process.

To install the app and its dependencies from the project folder, run `py -m pip install .` on Windows or `python3 -m pip install .` on macOS and Linux. Then start it with `pi-image-compiler`.

## Contributing

Bug reports and pull requests are welcome. For substantial changes, open an issue first to discuss what you would like to change.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
