"""Bongo entry point for the shared, guarded fabrication/assembly exporter."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from artifacts import export

def main():export('bongo-fury')

if __name__=='__main__':main()
