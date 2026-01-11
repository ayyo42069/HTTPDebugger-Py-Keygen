import random
import ctypes
import winreg
from ctypes import wintypes


class KeyGenerator:

    @staticmethod
    def create() -> str:
        while True:
            v1 = random.randint(0, 254)
            v2 = random.randint(0, 254)
            v3 = random.randint(0, 2**31 - 1)
            v3_mod = v3 % 255

            key = "{:02X}{:02X}{:02X}7C{:02X}{:02X}{:02X}{:02X}".format(
                v1,
                (v2 ^ 0x7C) & 0xFF,
                (~v1) & 0xFF,
                v2,
                v3_mod,
                (v3_mod ^ 7) & 0xFF,
                (v1 ^ (~v3_mod & 0xFF)) & 0xFF
            )

            if len(key) == 16:
                return key


class NameGenerator:

    @staticmethod
    def get_volume_serial(drive_letter: str = "C") -> int:
        kernel32 = ctypes.windll.kernel32

        volume_name_buffer = ctypes.create_unicode_buffer(256)
        file_system_name_buffer = ctypes.create_unicode_buffer(256)
        serial_number = wintypes.DWORD()
        max_component_length = wintypes.DWORD()
        file_system_flags = wintypes.DWORD()

        root_path = f"{drive_letter}:\\"

        result = kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(root_path),
            volume_name_buffer,
            ctypes.sizeof(volume_name_buffer),
            ctypes.byref(serial_number),
            ctypes.byref(max_component_length),
            ctypes.byref(file_system_flags),
            file_system_name_buffer,
            ctypes.sizeof(file_system_name_buffer)
        )

        if result:
            return serial_number.value
        return 0

    @staticmethod
    def parse_version_string(version_str: str) -> int:
        if not version_str:
            return 0

        collected = []
        for char in reversed(version_str):
            if char == ' ':
                break
            if char != '.':
                collected.append(char)

        collected.reverse()
        result_str = ''.join(collected)

        if result_str and result_str.isdigit():
            return int(result_str)
        return 0

    @staticmethod
    def get_app_version() -> str:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\MadeForNet\HTTPDebuggerPro"
            ) as key:
                value, _ = winreg.QueryValueEx(key, "AppVer")
                return str(value)
        except (FileNotFoundError, OSError):
            return ""

    def create(self, version_override: int | None = None) -> str:
        if version_override is not None:
            parsed_ver = version_override
        else:
            app_version = self.get_app_version()
            parsed_ver = self.parse_version_string(app_version) if app_version else 1

        volume_serial = self.get_volume_serial("C")
        not_serial = (~volume_serial) & 0xFFFFFFFF
        result = parsed_ver ^ ((not_serial >> 1) + 736) ^ 0x590D4

        return f"SN{result}"


class HTTPKeygen:

    REG_PATH = r"Software\MadeForNet\HTTPDebuggerPro"

    def __init__(self):
        self.key_gen = KeyGenerator()
        self.name_gen = NameGenerator()

    def create(self, version_override: int | None = None) -> tuple[str, str]:
        value_name = self.name_gen.create(version_override)
        key_value = self.key_gen.create()

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.REG_PATH) as key:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, key_value)

        return value_name, key_value

    def generate_only(self, version_override: int | None = None) -> tuple[str, str]:
        value_name = self.name_gen.create(version_override)
        key_value = self.key_gen.create()
        return value_name, key_value


def main():
    print("=" * 50)
    print("HTTP Debugger Keygen")
    print("=" * 50)
    print()

    keygen = HTTPKeygen()
    value_name, key_value = keygen.generate_only()

    print(f"Registry Path: HKEY_CURRENT_USER\\{HTTPKeygen.REG_PATH}")
    print(f"Value Name:    {value_name}")
    print(f"Key Value:     {key_value}")
    print()

    volume_serial = NameGenerator.get_volume_serial("C")
    print(f"Volume Serial: {volume_serial} (0x{volume_serial:08X})")

    app_version = NameGenerator.get_app_version()
    if app_version:
        print(f"App Version:   {app_version}")
        print(f"Parsed Ver:    {NameGenerator.parse_version_string(app_version)}")
    else:
        print("App Version:   (not found)")

    print()

    response = input("Write to registry? (y/N): ").strip().lower()
    if response == 'y':
        value_name, key_value = keygen.create()
        print(f"\n[+] Written: {value_name} = {key_value}")
    else:
        print("Cancelled.")


if __name__ == "__main__":
    main()
