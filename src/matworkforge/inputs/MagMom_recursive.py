import os
import shutil
import toml
from pymatgen.io.vasp.inputs import Poscar
# Define element-specific magnetic moments

def read_spin_pairs(filename):
    spin_pairs = {}
    with open(filename, 'r') as f:
        lines = f.readlines()
    for line in lines:
        if not line.strip().startswith('#') and len(line) >1:
            parts = line.strip().split(',')
            #make dict key tuple with idx(s)
            key = tuple([int(p.strip()) for p in parts if p.strip().isdigit()])
            #get spin -- if not assigned, default is up
            spin = parts[-1].strip() if parts[-1].strip().isalpha() else 'up'
            spin_pairs[key] = spin
    return spin_pairs

def assign_magnetic_moments(struc, spin_pairs):
    """
    Assign magnetic moments to atoms based on spin pairs and element type.
    """
    userdir = os.path.expanduser('~/wf-user-files')
    with open(os.path.join(userdir,'MagMom_dict.txt'),'r') as mm:
        mm_lines = mm.readlines()
        
    magnetic_moments = {}
    for x in mm_lines:
        x_split = x.split(':')
        y = x_split[1].strip('\n')
        magnetic_moments.update({f'{x_split[0]}':float(f'{y}')})
    
    atom_to_element = struc.labels
    magmom = [magnetic_moments.get(element, 0.6) for element in atom_to_element]  # Default all moments
    for key, spin in spin_pairs.items():
        for x in key:
            if spin.lower() == 'up':
                pass #no need to change it since it's positive
            elif spin.lower() == 'down':
                magmom[x] *= -1 #set spin negative
    
    return magmom

def generate_magmom_line(poscar, magmom):
    """
    Create the `MAGMOM` line preserving the element order in POSCAR.
    """
    magmom_line = []
    index = 0
    #get elements & atoms from poscar
    elements = poscar.site_symbols
    num_atoms = poscar.natoms
    
    for elem, count in zip(elements, num_atoms):
        element_moments = magmom[index:index + count]

        # Group consecutive identical moments
        group_start = 0
        while group_start < len(element_moments):
            group_moment = element_moments[group_start]
            group_count = 0

            for i in range(group_start, len(element_moments)):
                if element_moments[i] == group_moment:
                    group_count += 1
                else:
                    break

            magmom_line.append(f"{group_count}*{group_moment:.1f}")
            group_start += group_count

        index += count

    return " ".join(magmom_line)

def find_files_recursive(pattern, mod):
    """
    Recursively find files matching the given pattern.
    """
    matched_files = []
    for root, dirs, files in os.walk("."):
        for file in files:
            if mod != None:
                if root.endswith(mod) and pattern in file:
                    matched_files.append(os.path.join(root, file))
            elif mod == None:
                if pattern in file:
                    matched_files.append(os.path.join(root, file))
    return matched_files

def get_incar_params():
    '''Gets custom incar parameters from wf-user-files directory'''
    userdir = os.path.expanduser('~/wf-user-files')
    param_file = os.path.join(userdir,'opt_incar_params.toml')
    custom_incar_params = toml.load(param_file)
    return custom_incar_params

def process_poscar_files(settings,mod = None):
    # Find all POSCAR files with the pattern POSCAR_modified_*.vasp
    poscar_files = find_files_recursive("POSCAR_",mod)
    poscar_files = [file for file in poscar_files if file.endswith(".vasp")]
    
    if not poscar_files:
        print("No POSCAR_*.vasp files found!")
        return

    print(f"Found {len(poscar_files)} files.")
    
    #check INCAR params to see if running spin polarized
    custom_incar_params = get_incar_params()
    set_params = settings['incar-params']
    if len(set_params) >0:
        custom_incar_params.update(set_params)
    
    if 'ISPIN' in custom_incar_params.keys():
        if custom_incar_params.get('ISPIN') == 1:
            print('Calculations are not spin polarized. MAGMOM not required.')
            return
        
    spin_file = settings['spin-file']
    
    #copy SpinPairs file to dir
    userdir = os.path.expanduser('~/wf-user-files')
    fullpath = os.path.join(userdir, spin_file)
    shutil.copy(fullpath, os.getcwd())
    
    if not os.path.exists(spin_file):
        print(f"{spin_file} not found in the directory.")
        return

    for poscar_file in poscar_files:
        #print(f"Processing {poscar_file}...")

        # Read POSCAR and SpinPairs
        poscar = Poscar.from_file(poscar_file)
        struc = poscar.structure
        spin_pairs = read_spin_pairs(spin_file)

        # Assign magnetic moments
        magmom = assign_magnetic_moments(struc, spin_pairs)

        # Generate MAGMOM line
        magmom_line = generate_magmom_line(poscar, magmom)

        # Write output MAGMOM line to file
        output_file = f"{poscar_file.replace('.vasp', '_MAGMOM.txt')}"
        with open(output_file, "w") as f:
            f.write(f"MAGMOM = {magmom_line}\n")
        
        print(f"Generated MAGMOM line saved to {output_file}.")
