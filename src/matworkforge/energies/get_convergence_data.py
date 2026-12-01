#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Convergence data collection.
Author: Dorothea Fennell
Changelog:
    11-23-26: File created, comments added
"""
import os
import pandas as pd
from pymatgen.io.vasp import Vasprun, Outcar, Kpoints, Incar

def get_dirs(base_dir):
    '''Runs through all directories in base directory and returns list of directories.'''
    test_dirs=[]
    converge_types = ['K-Point','ENCUT']
    for root, dirs, files in os.walk(base_dir):
        for c in converge_types:
            if c in root and 'OUTCAR' in files:
                test_dirs.append(root)
    test_dirs.sort()
    return test_dirs

def get_data(test_dir):
    '''Gets energies and run time data for test_dir.'''
    #get test type & value
    if 'K-Point' in test_dir:
        test_type = 'k-point'
        kpoint_file = Kpoints.from_file(f'{test_dir}/KPOINTS')
        kpts = kpoint_file.kpts[0]
        value = str(kpts).strip('()').replace(', ','x')
    elif 'ENCUT' in test_dir:
        test_type = 'ENCUT'
        incar_file = Incar.from_file(f'{test_dir}/INCAR')
        value = str(incar_file.get('ENCUT'))

    #get vasprun
    vpr = Vasprun(f'{test_dir}/vasprun.xml')
    outcar = Outcar(f'{test_dir}/OUTCAR')
    
    #get final energy
    toten = vpr.final_energy
    
    #get run time
    run_time = outcar.run_stats['Elapsed time (sec)']
    
    #create series
    data_ser = pd.Series({'Parameter':test_type,'Value':value,'Total E (eV)':toten,'Run Time (sec)':run_time})
    return data_ser

def get_convergence_data():
    '''Gets all data for convergence testing.'''
    base_dir = os.getcwd()

    #get test dirs
    test_dirs = get_dirs(base_dir)
    
    #make sure test_dirs isnt empty
    if not test_dirs:
        print('No convergence test directories found.')
        return
    
    #get data
    data_list = []
    for test_dir in test_dirs:
        data_ser = get_data(test_dir)
        data_list.append(data_ser)
    
    #make dataframe
    df = pd.DataFrame(data=data_list)
    #write csv
    df.to_csv('convergence-test-data.csv',index=False)
    print('Convergence test data written to csv.')