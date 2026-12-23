from pathlib import Path

path = Path(r"C:\Users\Yash Sharma\OneDrive\Desktop")

try:
    test = path / "FileGuard_Test"
    test.mkdir(exist_ok=True)
    print("Folder created successfully!")
except Exception as e:
    print("Error:", e)