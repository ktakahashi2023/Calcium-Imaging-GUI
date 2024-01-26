"""
This module contains entry points to analyses functions to
ease development process. It is strongly suggested to use this as an entry point only,
and to always work in the scope of interest via debuggers.
"""
import os
from gui.analyses import CalciumImaging, RetinotopicMapper

os.chdir(r"C:\ci_dev\maja_folder")
# calcium_imaging = CalciumImaging(
#     experiment_directory=os.path.join(os.getcwd(), 'gabor_mapping')
# )
# calcium_process_stack = calcium_imaging.process_stack()

# %%

retinotopic_mapping = RetinotopicMapper(
    ttl_directory=os.path.join(os.getcwd(), 'retinotopic_mapping', 'ttl_output'),
    wfield_directory=os.path.join(os.getcwd(), 'retinotopic_mapping')
)
retinotopy_process_stack = retinotopic_mapping.generate_maps()
