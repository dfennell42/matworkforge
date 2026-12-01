#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Set up convergence testing
Author: Dorothea Fennell
Changelog:
    11-23-26: File created, comments added.
"""
#import
import os
import sys
import shutil

from pymatgen.io.vasp import Kpoints, Incar, Poscar
from pymatgen.io.vasp.sets import MPRelaxSet
from pymatgen.core.structure import Structure

from .VASP_input import get_incar_params, ldau_tags
from .MagMom_recursive import process_poscar_files
from .POTCAR_cat import process_directories
from .modINCAR import update_incar_with_magmom, find_magmom_file

#functions
def check_input(user_input):
    if user_input.lower() == 'exit':
        print('Exiting...')
        sys.exit()
        
def get_poscar(test_dir,settings):
    '''Create POSCAR file'''
    #Get poscar file from ~/wf-user-files
    userdir = os.path.expanduser('~/wf-user-files')
    poscar = settings['poscar-file']
    fullpath = os.path.join(userdir, poscar)
    #read structure and and write as POSCAR
    struc = Structure.from_file(fullpath)
    poscar = Poscar(struc)
    poscar_path = os.path.join(test_dir,'POSCAR_convergence_test.vasp')
    #write file
    poscar.write_file(poscar_path)
    return poscar

def get_incar(test_dir,settings,poscar):
    '''Get INCAR file.'''
    #Get INCAR settings
    set_params = settings['incar-params']
    custom_incar_params = get_incar_params()
    if len(set_params) > 0:
        custom_incar_params.update(set_params)
    #check if ignore sym = true
    ignore_sym = settings['ignore-symmetry']
    if ignore_sym == True:
        custom_incar_params.update({'ISYM':-1})
    
    #create incar
    incar = Incar.from_dict(MPRelaxSet(poscar.structure).incar)
    # Apply custom INCAR parameters if provided
    if custom_incar_params:
        incar.update(custom_incar_params)
    
    #Update LDAU params if necessary
    if 'LDAU' in incar.keys():
        if incar['LDAU'] == False:
            new_incar = incar.copy()
            for key in incar.keys():
                if key.startswith('LDAU'):
                    new_incar.pop(key)
            #add ldau = false back in 
            new_incar.update({'LDAU':False})
            incar = new_incar
        elif incar['LDAU'] == True:
            #have to update LDAUU, LDAUJ, & LDAUL because the way pymatgen writes them
            new_params = ldau_tags(poscar, custom_incar_params)
            incar.update(new_params)
    else:
        pass
    
    #write INCAR
    incar.write_file(os.path.join(test_dir,'INCAR'))

def get_input_files(base_dir,settings,test_type):
    '''Get input files for convergence test'''
    #make test dir
    if test_type == 'k-point':
        dirname = 'K-Point'
    elif test_type == 'encut':
        dirname = 'ENCUT'
    test_dir = os.path.join(base_dir,dirname)
    os.makedirs(test_dir,exist_ok=True)
    
    #Create POSCAR
    poscar = get_poscar(test_dir,settings)
    
    #Create INCAR
    get_incar(test_dir,settings,poscar)
    
    #if not kpoint testing
    if test_type != 'k-point':
        kpoints = settings['kpoints']
        if kpoints['style'].lower() == 'gamma':
            kpt_file = Kpoints.gamma_automatic(kpoints['kpoint-grid'],kpoints['shift'])
        elif kpoints['style'].lower() == 'monkhorst' or kpoints['style'].lower() == 'monkhorst-pack':
            kpt_file = Kpoints.monkhorst_automatic(kpoints['kpoint-grid'],kpoints['shift'])
        #write kpoints
        kpt_file.write_file(os.path.join(test_dir,'KPOINTS'))
    
    #get magmom
    process_poscar_files(settings,mod=dirname)
    
    #modify INCAR with magmom
    magmom_file = find_magmom_file(test_dir)
    update_incar_with_magmom(os.path.join(test_dir,'INCAR'), magmom_file)
    
    #get POTCAR
    process_directories(os.getenv('POT_PATH'),vac=False,add=False)
    
    #return test dir
    return test_dir

def kpoint_testing(val_dir,val,grid_style):
    '''Get KPOINTS file for each test value dir.'''
    #convert capital X to lowercase if necessary
    val.replace('X','x')
    #split val string into grid
    grid = [int(x) for x in val.split('x')]
    #make sure list is correct length
    if len(grid) != 3:
        print(f'Input value "{val}" could not be used as a k-grid. Skipping...')
        return
    
    #create kpoints file
    if grid_style == 'monkhorst':
        kpt_file = Kpoints.monkhorst_automatic(grid)
    elif grid_style == 'gamma':
        kpt_file = Kpoints.gamma_automatic(grid)
    elif grid_style == None:
        print('Grid generation style not selected. Exiting...')
        sys.exit()
        
    #write file
    kpt_file.write_file(os.path.join(val_dir,'KPOINTS'))

def encut_testing(val_dir,val):
    '''Modifies ENCUT values in INCAR.'''
    #get incar
    incar = Incar.from_file(os.path.join(val_dir,'INCAR'))
    #convert val to int
    encut = int(val)
    #update incar
    incar.update({'ENCUT':encut})
    #write updated incar file
    incar.write_file(os.path.join(val_dir,'INCAR'))

def get_test_dirs(test_dir,test_type,test_vals,grid_style=None):
    '''Set up dirs for each test value.'''
    #files to copy
    files_to_copy = ['INCAR','POTCAR']
    #loop over values
    for val in test_vals:
        #make dir
        val.replace('X','x')
        val_dir = os.path.join(test_dir,val)
        os.makedirs(val_dir,exist_ok=True)
        #copy files
        for file in files_to_copy:
            src_file = os.path.join(test_dir,file)
            dest_file = os.path.join(val_dir,file)
            shutil.copy2(src_file,dest_file)
        #copy poscar
        shutil.copy2(f'{test_dir}/POSCAR_convergence_test.vasp',f'{val_dir}/POSCAR')
        #if not testing kpoint convergence
        if test_type != 'k-point':
            shutil.copy2(f'{test_dir}/KPOINTS',f'{val_dir}/KPOINTS')
        #set up test
        if test_type == 'k-point':
            kpoint_testing(val_dir, val, grid_style)
        elif test_type == 'encut':
            encut_testing(val_dir, val)
    
    print('Convergence test directories set up.')
        
def set_up_convergence(settings, test_type=None, test_vals=None, grid_style=None):
    '''Set up convergence testing given user input.'''
    base_dir = os.getcwd()
    
    #User Input
    if not all((test_type,test_vals)):
        print('\nIf you would like to exit at any point, type "exit" into any input prompt.')
    #get test type
    if test_type == None:
        print('\nWhat type of convergence testing would you like to set up?')
        print('1: K-Point')
        print('2: ENCUT')
        test_num = input("Enter the number of your choice: ")
        check_input(test_num)
        if test_num == '1':
            test_type = 'k-point'
        elif test_num == '2':
            test_type = 'encut'
    #get kpoint style
    if test_type == 'k-point' and grid_style == None:
        print('\nWhat style k-grid do you want to use?')
        print('1: Monkhorst-Pack')
        print('2: Gamma')
        grid_num = input('Enter the number of your choice: ')
        check_input(grid_num)
        if grid_num == '1':
            grid_style = 'monkhorst'
        elif grid_num == '2':
            grid_style = 'gamma'
    #get values
    if test_vals == None:
        print('\nWhat values would you like to use?')
        print("If inputting k-grids, please format as 3 values separated by x's. eg. 4x4x1")
        print('For all testing types, please input values as a comma-separated list.')
        test_val_str = input('Enter values: ')
        check_input(test_val_str)
        #convert str to list
        test_vals = test_val_str.strip().split(',')
    elif test_vals != None:
        test_vals = test_vals.strip().split(',')
        
    #Set up test dir & input files
    test_dir = get_input_files(base_dir, settings, test_type)
    
    #set up dirs for each individual test val
    get_test_dirs(test_dir, test_type, test_vals, grid_style)