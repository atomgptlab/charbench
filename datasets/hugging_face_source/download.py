from datasets import load_dataset
from tqdm import tqdm

dataset_suffixes = ["insgpt_dft_nosg","uvvisgpt_dft_nosg","nqrgpt_dft_nosg","ramangpt_dft_nosg","irgpt_dft_nosg","spectragpt-vlm-ins","spectragpt-vlm-ins","diffractgpt-vlm","spectragpt-vlm-uvvis","spectragpt-vlm-nqr","spectragpt-vlm-raman","nqrgpt_dft","insgpt_dft","uvvisgpt_dft","ramangpt_dft","diffractgpt_jarvis_dft","microscopygpt_jarvisdft_2d"]

dataset_prefix = "atomgptlab/"

datasets = [f"atomgptlab/{name}" for name in dataset_suffixes]

# not mirrored under atomgptlab/ (404 there); only published under knc6/
datasets.append("knc6/spectragpt-vlm-ir")

name = datasets[-1]
dataset = load_dataset(name)
folder = name.split("/")[-1]
dataset.save_to_disk(f"./{folder}")

#for i in tqdm(datasets):
#    dataset = load_dataset(i)
#    folder = i.split("/")[-1]
#    dataset.save_to_disk(f"./{folder}")

