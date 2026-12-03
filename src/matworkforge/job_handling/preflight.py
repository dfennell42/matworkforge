#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Runs pre-calculation checks and verifies input files. 
Author: Dorothea Fennell
Changelog:
    6-23-26: File created, comments added
    6-24-26: Command finished, added Rich for printing.
    11-23-26: Updated to check convergence tests.
    12-3-26: Updated to check for complete list of meta-gga functionals.
"""
#import modules
import os
import warnings
import pandas as pd
from rich import print as rprint
from pymatgen.io.vasp.inputs import Poscar, Incar, Kpoints, Potcar
from tabulate import TableFormat,Line,DataRow
#def functions
def get_dirs(base_dir):
    '''Gets list of calculation directories.'''
    calc_dirs = []
    for root, dirs, files in os.walk(base_dir):
        dir_names = ('VASP_inputs','_Added','_Removed','PDOS')
        converge_types = ('K-Point','ENCUT')
        if root.endswith((dir_names)):
            calc_dirs.append(root)
        elif any(c in root for c in converge_types):
            if not root.endswith((converge_types)):
                calc_dirs.append(root)
    return calc_dirs

def check_inputs(base_dir,calc_dir):
    '''Checks VASP input files.'''
    calc_name = calc_dir.replace(f'{base_dir}','.')
    err_list = []
    #check POSCAR
    try:
        poscar = Poscar.from_file(f'{calc_dir}/POSCAR')
    except Exception as e:
        if type(e) == ValueError and str(e).startswith('default_names'):
            err_list.append({'Calc Dir':calc_name,'File':'POTCAR','Error':"Species in POSCAR & POTCAR don't match"})
        else:
            err_list.append({'Calc Dir':calc_name,'File':'POSCAR','Error':e.args[1]})
    
    #check incar
    try:
        incar = Incar.from_file(f'{calc_dir}/INCAR')
    except Exception as e:
        err_list.append({'Calc Dir':calc_name,'File':'INCAR','Error':e.args[1]})
    else:
        #update allowed INCAR params for complete list of metagga functionals as listed on vasp.at/wiki/METAGGA
        metagga_vals = ['TPSS','TPSS_X','TPSS_C','RTPSS','RTPSS_X','RTPSS_C','M06L','M06L_X','M06L_C','MS0','MS0_X','MS0_C','MS1','MS1_X','MS1_C','MS2','MS2_X','MS2_C','SCAN','SCAN_X','SCAN_C','RSCAN','RSCAN_X','RSCAN_C','R2SCAN','R2SCAN_X','R2SCAN_C','SREGTM1','SREGTM2','SREGTM3','TASK_X','LAK','LAK_X','LAK_C','MSPBEL','MSRPBEL','MSB86BL','RMSPBEL','RMSRPBEL','RMSB86BL','SCANL','RSCANL','R2SCANL','OFR2','SREGTM2L','MBJ','LMBJ']
        incar.INCAR_PARAMS.update({'METAGGA':{'values':metagga_vals}})
        #check params
        with warnings.catch_warnings(record=True) as w:
            incar.check_params()
        incar_errs = [i.message.args[0] for i in w]
        if len(incar_errs) >0:
            err_list.append({'Calc Dir':calc_name,'File':'INCAR','Error':f'Parameter Error(s):{incar_errs}'})
    
    #check POTCAR
    try:
        potcar = Potcar.from_file(f'{calc_dir}/POTCAR')
    except Exception as e:
        err_list.append({'Calc Dir':calc_name,'File':'POTCAR','Error':e.args[1]})
                
    #check KPOINTS
    try:
        kpoints = Kpoints.from_file(f'{calc_dir}/KPOINTS')
    except Exception as e:
        err_list.append({'Calc Dir':calc_name,'File':'KPOINTS','Error':e.args[1]})
    
    #dict to series
    err_ser = pd.DataFrame(err_list)
    return err_ser

def print_preflight():
    '''Gets dirs, checks input and prints any errors to command line.'''
    base_dir = os.getcwd()
    #get dirs
    calc_dirs = get_dirs(base_dir)
    def sort_dirs(data):
        if 'Modification_' in data:
            part = data.partition('Modification_')[2]
            num = part.split('/')[0]
            return int(num)
        elif 'K-Point' in data:
            basename = os.path.basename(data).split('x')
            return int(basename[0])
        elif 'ENCUT' in data:
            basename = os.path.basename(data)
            return int(basename)
    calc_dirs.sort(key=sort_dirs)
    #get errors
    err_list = []
    for calc in calc_dirs:
        err_ser = check_inputs(base_dir, calc)
        #check to make sure series isn't empty
        if not err_ser.empty:
            err_list.append(err_ser)
    #check if list is empty
    if not err_list:
        rprint('[green]Preflight check passed! Calculations are ready to submit.[/green]')
        return
    #convert to df
    df = pd.concat(err_list)
    #custom table format
    table = TableFormat(
        lineabove=Line("", "", "", ""),
        linebelowheader=Line("", "─", "┼", ""),
        linebetweenrows=None,
        linebelow=None,
        headerrow=DataRow("", "│", ""),
        datarow=DataRow("", "│", ""),
        padding=2,
        with_header_hide=None,
        )
    rprint('\n[red1]Preflight check failed. Please fix following errors before submitting.[/]')
    print(df.to_markdown(index=False,tablefmt=table))
    
    