# This script generates a unique RSVP token for each family in guests.csv and adds it as a new column.
import csv
import secrets
import os
import sys
import argparse

# Add the parent directory to sys.path so we can import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.utils.data import load_families, save_families

def add_tokens(infile='data/guests.csv', outfile='data/guests.csv'):
    """Generate unique tokens for each family and save them."""
    # First load families using our data module
    families = load_families()
    
    # Add tokens to families that don't have them
    for fam in families:
        if not hasattr(fam, 'token') or not fam.token:
            fam.token = secrets.token_urlsafe(8)
    
    # Save the updated families
    save_families(families)
    
    print(f'Tokens added to {len(families)} families.')
    return len(families)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Add unique tokens to families')
    parser.add_argument('--infile', default='data/guests.csv', help='Input CSV file')
    parser.add_argument('--outfile', default='data/guests.csv', help='Output CSV file')
    args = parser.parse_args()
    
    add_tokens(args.infile, args.outfile)
