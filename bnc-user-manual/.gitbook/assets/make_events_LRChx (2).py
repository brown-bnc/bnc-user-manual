## This is an example script that converts behavioral data from psychopy into the events.tsv format required by BIDS
## this script expects to find csv files for the DEMODAT2 visual hemifield localizer (LRChx)
## in a behavioral folder within the BIDS source directory: BIDSDIR/sourcedata/sub-xxx/ses-xx/beh/ 
## The resulting events.tsv files are output into: BIDSDIR/sub-xx/ses-xx/func/ .


# To run this on the command line, type: python make_events_LRChx.py --subj sub-101 --sess ses-01 --bids_dir /oscar/home/gleblan1/data/Demodat2/updated_events_scripts/singlesubject/xnat-exports/bnc/study-demodat2/bids

import glob
import numpy as np
import pandas as pd
import os
import argparse
import warnings

## take as input base directory, subject number, session number
parser = argparse.ArgumentParser(description='automatically convert DEMODAT PsychoPy behavioral files to BIDS events.tsv files')
parser.add_argument('--subj',type=str,help='subject in sub-000 format', required=True)
parser.add_argument('--sess',type=str,help='session (string) e.g. ses-01', required=True)
parser.add_argument('--bids_dir',help='full path to top level of BIDS directory', required=True)
args = parser.parse_args()

## find all behavioral files for that subject and session
datadir = os.path.join(args.bids_dir,'sourcedata',args.subj, args.sess, 'beh')
outdir = os.path.join(args.bids_dir, args.subj, args.sess, 'func')
datafiles = glob.glob(os.path.join(datadir, '*Checks*csv'))

print('\nfound behavioral files:')
print(datafiles)

# throw a warning if we find any behavioral data that doesn't come from one of these two tasks
for datafile in datafiles:
    if 'Checks' not in datafile:
        warnings.warn("Warning: task not recognized for file " + datafile)

############################################
## Combined Visual Hemifield + Keypress Events
############################################

# The checkerboard was shown in alternating blocks of 12s per hemifield.
checkHemiDur = 12

for fnum, datafile in enumerate(datafiles):
    df = pd.read_csv(datafile, header=0)

    # Checkerboard block onsets.
    left_checks = pd.DataFrame({
        'onset': df["LeftBlockStart"].dropna().values,
        'duration': checkHemiDur,
        'trial_type': 'left_checks'
    })

    right_checks = pd.DataFrame({
        'onset': df["RightBlockStart"].dropna().values,
        'duration': checkHemiDur,
        'trial_type': 'right_checks'
    })

    # Keypress events: retain rows with both a response time and response,
    # then classify the response using the mapping in the original script.
    keypress_df = df.loc[:, ['keyrespTime', 'response']].dropna().copy()
    keypress_df['trial_type'] = keypress_df['response'].map(
        lambda x: 'right_keypress' if str(x) == '2'
        else ('left_keypress' if str(x).upper() == 'Y' else None)
    )
    keypress_df = keypress_df.dropna(subset=['trial_type'])
    keypress_events = pd.DataFrame({
        'onset': keypress_df['keyrespTime'].values,
        'duration': 0,
        'trial_type': keypress_df['trial_type'].values
    })

    # Combine both tasks into one events file and sort all events by onset.
    events_df = pd.concat(
        [left_checks, right_checks, keypress_events],
        ignore_index=True
    ).sort_values('onset').reset_index(drop=True)

    # Keep only the three requested BIDS event columns.
    events_df = events_df[['onset', 'duration', 'trial_type']]

    outfilename = os.path.join(
        outdir,
        f'{args.subj}_{args.sess}_task-checks_run-0{fnum+1}_events.tsv'
    )

    events_df.to_csv(outfilename, sep="\t", index=False)
    print('\ncreated file: ' + outfilename)
