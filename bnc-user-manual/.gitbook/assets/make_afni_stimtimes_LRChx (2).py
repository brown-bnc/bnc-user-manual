## This is an example script that reads events.tsv files in BIDS format and creates .1D stimulus timing files AFNI needs for programs like 3dDeconvolve.
## The resulting .1D files are output into: BIDSDIR/derivatives/afni/sub-xx/ses-xx/stimtimes/ .

# To run this command, type: python make_afni_stimtimes_LRChx.py --subj sub-<ID> --sess ses-<ID> --bids_dir <bids_dir>

import glob
import numpy as np
import pandas as pd
import os
import argparse

# take as input: bids directory, subject number, session number
parser = argparse.ArgumentParser(description='automatically convert BIDS events.tsv files to stimulus timing .1D files required by AFNI')
parser.add_argument('--subj',type=str,help='subject in sub-000 format', required=True)
parser.add_argument('--sess',type=str,help='session (string) e.g. ses-01', required=True)
parser.add_argument('--bids_dir',help='full path to top level of BIDS directory', required=True)
args = parser.parse_args()

# find all behavioral files for that subject and session
# specify the BIDS directory with the events.tsv files and the output directory in the derivatives folder
datadir = os.path.join(args.bids_dir, args.subj, args.sess, 'func')
outdir = os.path.join(args.bids_dir,'derivatives','afni',args.subj,args.sess,'stimtimes')

# create the output directory if it doesn't yet exist
if not os.path.exists(outdir):
   os.makedirs(outdir)

# Find the combined events.tsv files created by make_events_LRChx.py.
# These tsv files contain timing information for both the checkerboard and keypress tasks
datafiles = sorted(glob.glob(os.path.join(datadir, '*task-checks*events.tsv')))

print('\\nfound task-checks events files:')
print(datafiles)

if not datafiles:
    raise FileNotFoundError(
        f"No task-checks events.tsv files found in {datadir}"
    )

# These are the four trial_type values written by the combined events script.
conditions = [
    'right_checks',
    'left_checks',
    'right_keypress',
    'left_keypress'
]

# Read each run separately so that each output 1D file has one line per run.
# Sorting the filenames keeps run order consistent (run-01, run-02, ...).
run_dataframes = []
for runidx, runfile in enumerate(datafiles):
    data_df = pd.read_csv(runfile, sep='\t', index_col=None, header=0)

    required_columns = {'onset', 'duration', 'trial_type'}
    missing_columns = required_columns.difference(data_df.columns)
    if missing_columns:
        raise ValueError(
            f"{runfile} is missing required columns: {sorted(missing_columns)}"
        )

    data_df['runidx'] = runidx
    run_dataframes.append(data_df)

alldata_df = pd.concat(run_dataframes, axis=0, ignore_index=True)

# Create one AFNI 1D file per condition, with onsets collapsed across runs.
# Each line corresponds to a run. A blank line is written when a condition
# has no events in a particular run, preserving run alignment.
for condition in conditions:
    outfilename = os.path.join(
        outdir,
        f'{args.subj}_checks_{condition}_stimtimes.1D'
    )

    with open(outfilename, 'w') as f:
        for runidx in range(len(datafiles)):
            onsets = alldata_df.loc[
                (alldata_df['runidx'] == runidx) &
                (alldata_df['trial_type'] == condition),
                'onset'
            ].tolist()

            f.write(' '.join(str(item) for item in onsets))
            f.write('\n')

    print('\ncreated AFNI 1D file:')
    print(outfilename)