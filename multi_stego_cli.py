import argparse
import numpy as np
from scipy.io import wavfile
from PIL import Image
import shutil
import os
import glob


# ==============================================================================
# CLI USAGE GUIDE
# ==============================================================================
def print_banner():
    """
    Prints an ASCII art banner for the tool.
    Checks if pyfiglet is installed and provides a fallback if not.
    """
    try:
        from pyfiglet import figlet_format
        cols = shutil.get_terminal_size(fallback=(80, 20)).columns
        art = figlet_format(" MultiStego", font="big", width=cols)
        print("\n==================================================================\n")
        print(art)
        print("==================================================================\n")
    except ImportError:
        print("================================================================")
        print(" MultiStego CLI: Your Steganography Tool ")
        print("================================================================")

def print_usage_guide():
    """
    Prints a detailed usage guide for the MultiStego CLI tool.
    """
    guide = """
    This tool allows you to extract hidden messages or a file inside
    another file (image/audio) as well as hide it.
    
    General Usage:
    python multi_stego_cli.py [flags]
    
    Available Flags:
    -e, --encrypt       : Encrypt a message or file into a host file.
    -d, --decrypt       : Decrypt a message or file from a host file.
    -t, --type [TYPE]   : Specify the file type (image, audio).
    -f, --file [PATH]   : Path to the input host file.
    -o, --output [PATH] : Path to the output file.
    -m, --message "[MSG]": The text message to hide (use quotes).
    -hf, --hide-file [PATH]: The path to the file you want to hide.
    -a, --auto [DIR]    : Scan a directory and automatically decrypt
                         all steganographic files found.
    """
    print(guide)


class ImageSteg:
    @staticmethod
    def convert_messg2bin(message):
        binary_list = []
        for character in message:
            binary_list.append(format(ord(character), '08b'))
        return binary_list

    @staticmethod
    def convert_int2bin(color_value):
        return format(color_value, '08b')

    @staticmethod
    def convert_bin2int(binary_string):
        return int(binary_string, 2)

    @staticmethod
    def change_lsb(color_binary, lsb):
        binary_list = list(color_binary)
        binary_list[-1] = lsb
        return ''.join(binary_list)

    @staticmethod
    def change_pixel_colors_lsb(binary_message, pixel_list, continue_bit):
        binary_message_index = 0
        for pixel_index in range(len(pixel_list)):
            new_colors = []
            for color_value in pixel_list[pixel_index]:
                color_binary = ImageSteg.convert_int2bin(color_value)
                if binary_message_index == 8:
                    if continue_bit == '1':
                        new_colors.append(ImageSteg.convert_bin2int(ImageSteg.change_lsb(color_binary, '1')))
                    else:
                        new_colors.append(ImageSteg.convert_bin2int(ImageSteg.change_lsb(color_binary, '0')))
                else:
                    new_colors.append(ImageSteg.convert_bin2int(ImageSteg.change_lsb(color_binary, binary_message[binary_message_index])))
                
                binary_message_index = binary_message_index + 1
            pixel_list[pixel_index] = (new_colors[0], new_colors[1], new_colors[2])    
        return pixel_list

    @staticmethod
    def perform_lsb_steg(new_img, binary_list):
        pixels = new_img.getdata()
        pixel_index = 0
        group_size = 3
        for index in range(len(binary_list)):
            current_pixel_list = []
            i = 0
            for i in range(group_size):
                current_pixel_list.append(pixels[pixel_index + i])
            new_pixels = []
            if index == len(binary_list) - 1:
                new_pixels = ImageSteg.change_pixel_colors_lsb(binary_message=binary_list[index], pixel_list=current_pixel_list, continue_bit='1')
            else:
                new_pixels = ImageSteg.change_pixel_colors_lsb(binary_message=binary_list[index], pixel_list=current_pixel_list, continue_bit='0')

            pixel_index = (i + 1) + pixel_index 
            yield(new_pixels)

    @staticmethod
    def encrypt(input_file, message, output_file):
        binary_list = ImageSteg.convert_messg2bin(message)
        print("Image encryption successful...")    

        image = Image.open(input_file)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        width, height = image.size
        new_img = image.copy()
        
        curr_x = 0
        curr_y = 0
        for pixel_list in ImageSteg.perform_lsb_steg(new_img=new_img, binary_list=binary_list):
            for pixel in pixel_list:
                new_img.putpixel((curr_x, curr_y), pixel)
                if curr_x == width - 1:
                    curr_x = 0
                    curr_y = curr_y + 1
                else:
                    curr_x = curr_x + 1
        new_img.save(output_file)   

    @staticmethod
    def decrypt_character_from_pixel_group(pixel_list):
        binary_string = ''
        continue_flag = ''
        index = 0
        for pixel in pixel_list:
            for color in pixel:
                color_list = list(ImageSteg.convert_int2bin(color))
                if index != 8:
                    binary_string += color_list[-1] 
                    index = index + 1
                else:
                    continue_flag = color_list[-1]
        character = chr(int(binary_string, 2))
        return character, continue_flag

    @staticmethod
    def decrypt(input_file):
        image = Image.open(input_file)
        pixels = list(image.getdata())
        GRP_SIZE = 3
        message = ''
        for index in range(0, len(pixels), GRP_SIZE):
            character, continue_flag = ImageSteg.decrypt_character_from_pixel_group(pixels[index : index + GRP_SIZE])
            message = message + character
            if continue_flag == '1':
                break
        print(f"\nDecrypted message: {message}")

    @staticmethod
    def decrypt_to_binary(input_file):
        """Decrypt and return the message as binary data for auto-decrypt feature"""
        try:
            image = Image.open(input_file)
            pixels = list(image.getdata())
            GRP_SIZE = 3
            message = ''
            for index in range(0, len(pixels), GRP_SIZE):
                character, continue_flag = ImageSteg.decrypt_character_from_pixel_group(pixels[index : index + GRP_SIZE])
                message = message + character
                if continue_flag == '1':
                    break
            return message.encode('utf-8')
        except Exception as e:
            print(f"Error decrypting image {input_file}: {e}")
            return None

    @staticmethod
    def encrypt_file(input_file, hidden_file, output_file):
        with open(hidden_file, 'r', encoding='utf-8') as f:
            message = f.read()
        ImageSteg.encrypt(input_file, message, output_file)

    @staticmethod
    def decrypt_file(input_file, output_file):
        image = Image.open(input_file)
        pixels = list(image.getdata())
        GRP_SIZE = 3
        message = ''
        for index in range(0, len(pixels), GRP_SIZE):
            character, continue_flag = ImageSteg.decrypt_character_from_pixel_group(pixels[index : index + GRP_SIZE])
            message = message + character
            if continue_flag == '1':
                break
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(message)
        print(f"Decrypted content saved to: {output_file}")


class AudioSteg:
    @staticmethod
    def turn_message_to_binary_string_list(message):
        binary_list = []
        for character in message:
            binary_list.append(format(ord(character), '08b'))
        return binary_list

    @staticmethod
    def convert_int2bin(value):
        if value < 0:
            value = value + (2**16)
        return format(value, '016b')

    @staticmethod
    def change_lsb(binary_string, bit):
        binary_list = list(binary_string)
        binary_list[-1] = bit
        return ''.join(binary_list)
        
    @staticmethod
    def convert_bin2int(value):
        if value[0] == '1':
            unsigned = int(value, 2)
            signed = unsigned - (2**16)
            return signed
        else:
            return int(value, 2)

    @staticmethod
    def encrypt(input_file, message, output_file):
        sample_rate, data = wavfile.read(input_file)
        if data.dtype != np.int16:
            raise ValueError("Expected 16 bit PCM WAV file")
        
        copy_of_data = np.copy(data)
        if data.ndim > 1:
            copy_of_data = copy_of_data.flatten()
        binary_list = AudioSteg.turn_message_to_binary_string_list(message=message)
        audio_index = 0
        for index in range(len(binary_list)):
            for bit in binary_list[index]:
                binary = AudioSteg.convert_int2bin(value=copy_of_data[audio_index])
                binary = AudioSteg.change_lsb(binary_string=binary, bit=bit)
                copy_of_data[audio_index] = AudioSteg.convert_bin2int(value=binary)
                audio_index = audio_index + 1
            binary = AudioSteg.convert_int2bin(copy_of_data[audio_index])
            if index != len(binary_list) - 1:
                binary = AudioSteg.change_lsb(binary_string=binary, bit='0')
            else:
                binary = AudioSteg.change_lsb(binary_string=binary, bit='1')
            copy_of_data[audio_index] = AudioSteg.convert_bin2int(binary)
            audio_index = audio_index + 1
        
        copy_of_data = copy_of_data.reshape(data.shape)
        wavfile.write(output_file, sample_rate, copy_of_data)
        print("Audio encryption successful...")

    @staticmethod
    def unsigned_bin2int(value):
        return int(value, 2)

    @staticmethod
    def read_group(group_list, character_length):
        binary_string = ''
        for index in range(character_length):
            binary = AudioSteg.convert_int2bin(group_list[index])
            binary_string += binary[-1]
        binary = AudioSteg.convert_int2bin(group_list[-1])    
        continue_bit = binary[-1]
        return chr(AudioSteg.unsigned_bin2int(value=binary_string)), continue_bit

    @staticmethod
    def decrypt(input_file):
        sample_rate, data = wavfile.read(input_file)
        data = data.flatten()
        GRP_SIZE = 9
        CHR_SIZE = 8
        message = ''
        for index in range(0, len(data), GRP_SIZE):
            character, continue_bit = AudioSteg.read_group(group_list=data[index:index + GRP_SIZE], character_length=CHR_SIZE)
            message += character
            if continue_bit == '1':
                break
        print(f"\nDecrypted message: {message}")

    @staticmethod
    def decrypt_to_binary(input_file):
        """Decrypt and return the message as binary data for auto-decrypt feature"""
        try:
            sample_rate, data = wavfile.read(input_file)
            data = data.flatten()
            GRP_SIZE = 9
            CHR_SIZE = 8
            message = ''
            for index in range(0, len(data), GRP_SIZE):
                character, continue_bit = AudioSteg.read_group(group_list=data[index:index + GRP_SIZE], character_length=CHR_SIZE)
                message += character
                if continue_bit == '1':
                    break
            return message.encode('utf-8')
        except Exception as e:
            print(f"Error decrypting audio {input_file}: {e}")
            return None

    @staticmethod
    def encrypt_file(input_file, hidden_file, output_file):
        with open(hidden_file, 'r', encoding='utf-8') as f:
            message = f.read()
        AudioSteg.encrypt(input_file, message, output_file)

    @staticmethod
    def decrypt_file(input_file, output_file):
        sample_rate, data = wavfile.read(input_file)
        data = data.flatten()
        GRP_SIZE = 9
        CHR_SIZE = 8
        message = ''
        for index in range(0, len(data), GRP_SIZE):
            character, continue_bit = AudioSteg.read_group(group_list=data[index:index + GRP_SIZE], character_length=CHR_SIZE)
            message += character
            if continue_bit == '1':
                break
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(message)
        print(f"Decrypted content saved to: {output_file}")


class PdfSteg:
    @staticmethod
    def encrypt(pdf_path, key, message, output_file_path):
        # Placeholder for PDF metadata steganography
        print("PDF encryption with metadata - feature not yet implemented")
        print(f"Would encrypt message '{message}' with key '{key}' into {pdf_path}")

    @staticmethod
    def encrypt_file(input_file, key, hidden_file, output_file):
        # Placeholder for PDF file hiding
        print("PDF file encryption - feature not yet implemented")
        print(f"Would hide {hidden_file} in {input_file} with key '{key}'")

    @staticmethod
    def decrypt(pdf_path):
        # Placeholder for PDF decryption
        print("PDF decryption - feature not yet implemented")
        print(f"Would decrypt message from {pdf_path}")

    @staticmethod
    def decrypt_file(input_file, output_file, key):
        # Placeholder for PDF file extraction
        print("PDF file decryption - feature not yet implemented")
        print(f"Would extract hidden file from {input_file} with key '{key}' to {output_file}")


def get_file_type(file_path):
    """Determine file type based on extension"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
        return 'image'
    elif ext in ['.wav']:
        return 'audio'
    else:
        return None


def auto_decrypt_directory(directory):
    """
    Automatically decrypt all steganographic files in the given directory
    and save them as .bin files in a 'decrypted_messages' folder
    """
    if not os.path.exists(directory):
        print(f"Error: Directory '{directory}' does not exist")
        return
    
    # Create output directory
    output_dir = os.path.join(directory, "decrypted_messages")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")
    
    # Supported file extensions
    image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.tiff', '*.gif']
    audio_extensions = ['*.wav']
    
    all_files = []
    
    # Collect all supported files
    for ext in image_extensions + audio_extensions:
        files = glob.glob(os.path.join(directory, ext))
        files.extend(glob.glob(os.path.join(directory, ext.upper())))
        all_files.extend(files)
    
    if not all_files:
        print(f"No supported steganographic files found in '{directory}'")
        print("Supported formats: Images (jpg, jpeg, png, bmp, tiff, gif), Audio (wav)")
        return
    
    print(f"Found {len(all_files)} potential steganographic files")
    print("=" * 60)
    
    success_count = 0
    
    for file_path in all_files:
        filename = os.path.basename(file_path)
        file_type = get_file_type(file_path)
        
        print(f"Processing: {filename} ({file_type})")
        
        try:
            # Generate output filename
            name_without_ext = os.path.splitext(filename)[0]
            output_file = os.path.join(output_dir, f"{name_without_ext}_decrypted.bin")
            
            # Decrypt based on file type
            if file_type == 'image':
                binary_data = ImageSteg.decrypt_to_binary(file_path)
            elif file_type == 'audio':
                binary_data = AudioSteg.decrypt_to_binary(file_path)
            else:
                print(f"  ❌ Unsupported file type for {filename}")
                continue
            
            if binary_data is not None and len(binary_data) > 0:
                # Save as binary file
                with open(output_file, 'wb') as f:
                    f.write(binary_data)
                
                print(f"  ✅ Decrypted and saved to: {os.path.basename(output_file)}")
                success_count += 1
            else:
                print(f"  ❌ No valid steganographic data found in {filename}")
                
        except Exception as e:
            print(f"  ❌ Error processing {filename}: {e}")
    
    print("=" * 60)
    print(f"Auto-decrypt complete!")
    print(f"Successfully processed: {success_count}/{len(all_files)} files")
    print(f"Decrypted files saved in: {output_dir}")
    
    if success_count > 0:
        print("\nNote: Files are saved as .bin format. You can:")
        print("- Open them with a text editor if they contain text")
        print("- Use appropriate software if they contain other file types")
        print("- Rename the extension if you know the original file type")


def encrypt(type, input_file, output_file, message, parser, hidden_file):
    if type == "image":
        if hidden_file:
            ImageSteg.encrypt_file(input_file=input_file, hidden_file=hidden_file, output_file=output_file)
        else:
            ImageSteg.encrypt(input_file=input_file, message=message, output_file=output_file)
    elif type == "audio":
        if hidden_file:
            AudioSteg.encrypt_file(input_file=input_file, hidden_file=hidden_file, output_file=output_file)
        else:
            AudioSteg.encrypt(input_file=input_file, message=message, output_file=output_file)
    else:
        parser.error("Accepted inputs for -t include image and audio")


def decrypt(type, input_file, parser, output_file):
    if type == "image":
        if output_file:
            ImageSteg.decrypt_file(input_file=input_file, output_file=output_file)
        else:
            ImageSteg.decrypt(input_file=input_file)
    elif type == "audio":
        if output_file:
            AudioSteg.decrypt_file(input_file=input_file, output_file=output_file)
        else:
            AudioSteg.decrypt(input_file=input_file)
    else:
        parser.error("Accepted inputs for -t include image and audio")


def main():
    print_banner()
    
    parser = argparse.ArgumentParser(description="</> Unified Steganography Tool - Hide messages in images and audio files")
    parser.add_argument('-d', '--decrypt', action='store_true', help='decrypt the file (requires -f option)')
    parser.add_argument('-e', '--encrypt', action='store_true', help='encrypt the file (requires -f -m -o options)')
    parser.add_argument('-f', '--file', required=False, type=str, help='path to the input file', metavar='INPUT_FILE')
    parser.add_argument('-o', '--output', required=False, type=str, help='path to the output file', metavar='OUTPUT_FILE')
    parser.add_argument('-m', '--message', required=False, type=str, help='message you want to add (use "")', metavar='MESSAGE')
    parser.add_argument('-t', '--type', required=False, type=str, help='type of steg you want to perform (image, audio)', metavar='TYPE')
    parser.add_argument('-hf', '--hide-file', required=False, type=str, help='path to file you want to hide', metavar='HIDE_FILE')
    parser.add_argument('-a', '--auto', required=False, type=str, help='scan a directory and automatically decrypt all steganographic files found', metavar='DIRECTORY')
    parser.add_argument('--help-guide', action='store_true', help='show detailed usage guide')
    
    args = parser.parse_args()

    if args.help_guide:
        print_usage_guide()
        return

    # If no arguments provided, show usage guide
    if not any(vars(args).values()):
        print_usage_guide()
        return

    if args.auto:
        auto_decrypt_directory(args.auto)
        return

    if not args.type and (args.encrypt or args.decrypt):
        parser.error("must specify -t/--type option")

    if args.encrypt and args.decrypt:
        parser.error("-e and -d are non-concurrent (use -e OR -d)")
    if not (args.decrypt or args.encrypt):
        parser.error("either -e or -d option must be used")
    
    if args.decrypt:
        if not args.file:
            parser.error("must include -f option")
        else:
            decrypt(type=args.type, input_file=args.file, parser=parser, output_file=args.output)
    elif args.encrypt:
        if args.output and (args.message or getattr(args, 'hide_file', None)):
            encrypt(type=args.type, input_file=args.file, output_file=args.output, message=args.message, parser=parser, hidden_file=getattr(args, 'hide_file', None))
        else:
            parser.error("must include -f (-m or -hf) -o options")


if __name__ == "__main__":
    main()