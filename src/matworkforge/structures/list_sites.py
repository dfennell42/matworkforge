#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Command list-sites
Author: Dorothea Fennell
Changelog:
    7-27-26: File created, comments added
    7-30-26: Updated to put try loop in read_pairs
    11-2-26: Updated to get pairs via inversion symmetry
    11-4-26: Updated to add loop to try wrapping middle layer to unit cell if pairs can't be identified the first time
    11-19-26: Fixed inversion pair identification
"""
#import
import os
import sys
import shutil
from pymatgen.core.structure import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
import numpy as np

def save_pairs_to_file(pairs, filename):
    with open(filename, 'w') as file:
        filestr = filename.strip('.txt').replace('_',' ')
        file.write(f'#{filestr}\n')
        for i,pair in enumerate(pairs):
            pair_str = str(pair).strip('[]')
            file.write(f"{i}: {pair_str}\n")

def identify_pairs(struc):
    '''Gets inversion pairs for structure using symmetry.'''
    #get spacegroup analyzer
    spga = SpacegroupAnalyzer(struc)
    #get inversion operations
    inv_ops = [op for op in spga.get_symmetry_operations() if np.allclose(op.rotation_matrix,-np.eye(3))]
    if not inv_ops:
        print('Structure is not inversion symmetric and pairs cannot be identified.')
        return False
    #define center
    cent = (inv_ops[0].translation_vector/2)%1
    #get sites
    sites = struc.sites
    #define idx lsit
    idx_pairs = []
    #create list for skipped idxs
    skipped_idxs = []
    #get idx pairs
    for i,site in enumerate(sites):
        target = 2 * cent - site.frac_coords
        for j, inv_site in enumerate(sites):
            #get the inverse coordinates
            inv_coords = inv_site.frac_coords
            dist, image = struc.lattice.get_distance_and_image(target,inv_coords)
            if dist < 1e-03:
                if any(j in pair for pair in idx_pairs):
                    continue
                else:
                    if i==j:
                        idx_pairs.append([i])
                    else:
                        idx_pairs.append([i,j])
    #sort list
    idx_pairs.sort(key=sort_by_idx)
    
    #check indices in list
    for i,site in enumerate(sites):
        if any(i in pair for pair in idx_pairs):
            continue
        else:
            skipped_idxs.append(i)
    
    #ensure list is correct length
    if len(skipped_idxs) > 0:
        print(f"Symmetry pairs couldn't be identified for {len(skipped_idxs)} atoms.")
        print(f"Skipped indices: {skipped_idxs}")
        return False
    #ensure site pairs are the same species
    for pair in idx_pairs:
        if len(pair) < 2:
            pass
        else:
            ele_i = sites[pair[0]].species_string
            ele_j = sites[pair[1]].species_string
            if ele_i != ele_j:
                print(f'Sites {i} and {j} are not the same element and your structure is NOT inversion symmetric.')
                return False
    #return idx pairs
    return idx_pairs

def get_pairs(settings):
    '''Writes list of atom pairs for each species in the structure.'''
    base_dir = os.getcwd()
    #get poscar
    userdir = os.path.expanduser('~/wf-user-files')
    poscar = settings['poscar-file']
    fullpath = os.path.join(userdir, poscar)
    shutil.copy(fullpath, os.path.join(base_dir,'POSCAR'))
    #get structure
    struc = Structure.from_file(os.path.join(base_dir,'POSCAR'))
    #print(type(struc))
    #get inversion pairs
    idx_pairs = identify_pairs(struc)
    #check if pairs were written
    if type(idx_pairs) == bool:
        print('Due to lack of symmetry, atom pairs could not be identified. Please check your structure and try again.')
        sys.exit()
    #get pairs for each element
    element_pairs = {}
    for e in struc.chemical_system_set:
        pair_list = []
        for pair in idx_pairs:
            ele = struc.sites[pair[0]].species_string
            if e == ele:
                pair_list.append(pair)
        element_pairs.update({f'{e}_pairs':pair_list})
    #save pairs to file
    for ep in element_pairs.keys(): 
        save_pairs_to_file(element_pairs[f'{ep}'], f'{ep}.txt')
        print(f"Pairs saved to {ep}.txt.")

def read_pairs(base_dir,element,settings):
    '''Read in pairs for wf modify.'''
    try:
        with open(os.path.join(base_dir,f'{element}_pairs.txt'),'r') as f:
            lines = f.readlines()
    except FileNotFoundError:
        get_pairs(settings)
        with open(os.path.join(base_dir,f'{element}_pairs.txt'),'r') as f:
            lines = f.readlines()
   
    #drop comment line
    lines = [l for l in lines if not l.startswith('#')]
    #get pairs
    pairs = {}
    for line in lines:
        parts = line.strip('\n').split(':')
        idx = parts[0]
        atoms = parts[1]
        atom_idxs = atoms.strip().split(',')
        pairs.update({idx:atom_idxs})
    
    #return pair dict
    return pairs

def sort_by_idx(pair):
    return pair[0]