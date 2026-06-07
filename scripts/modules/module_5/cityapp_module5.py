import sys
import os
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
from pandas.plotting import table
import glob
from pypdf import PdfWriter

# Retrieve arguments
STATE_LGD_CODE = sys.argv[1]
FILE_NAME = sys.argv[2]
HOME_DIR = os.path.expanduser("~")

print(f"Processing State LGD Code: {STATE_LGD_CODE}")
print(f"Target file suffix: {FILE_NAME}")

# 1. Load the Large Dense Villages geopackage
ldv_gdf = gpd.read_file(HOME_DIR + "/cityapp/geoserver_data/india/ldv_geopints.gpkg")

# 2. Format State Code to match geopackage (e.g., 21 -> 'a21')
state_code_str = f"a{int(STATE_LGD_CODE):02d}"
filtered_ldv = ldv_gdf[ldv_gdf.State_Code == state_code_str]

if filtered_ldv.empty:
    print(f"No records found for State Code: {state_code_str}")
    # Create an empty indicator PDF so the download doesn't crash
    fig, ax = plt.subplots(1, figsize=(10, 6))
    ax.text(0.5, 0.5, f"No Large Dense Villages found for State Code: {state_code_str}", 
            ha='center', va='center', fontsize=14)
    ax.axis('off')
    output_dir = HOME_DIR + "/cityapp/webapp/public/download_file"
    os.makedirs(output_dir, exist_ok=True)
    plt.savefig(output_dir + "/merged-pdf.pdf")
    plt.close()
    sys.exit(0)

# Extract State Name
STATE_NAME = filtered_ldv.iloc[0]['State_Name']
print(f"State Name identified: {STATE_NAME}")

# Create temp output directory
temp_dir = HOME_DIR + "/cityapp/saved_results/ldv_strategy/temp"
os.makedirs(temp_dir, exist_ok=True)

# 3. Create Table 1: District-wise counts
df_stats = pd.DataFrame(filtered_ldv.drop(columns='geometry'))
district_counts = df_stats.groupby('District_Name').size().reset_index(name='Large Dense Villages')
district_counts.rename(columns={'District_Name': 'District Name'}, inplace=True)
district_counts.index = np.arange(1, len(district_counts) + 1)

# Generate summary table PDF pages (30 rows max per page)
n_rows_per_page = 30
n_summary_pages = int(np.ceil(len(district_counts) / n_rows_per_page))

for idx in range(n_summary_pages):
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))
    ax.xaxis.set_visible(False)
    ax.yaxis.set_visible(False)
    ax.set_frame_on(False)
    
    start_row = idx * n_rows_per_page
    end_row = min((idx + 1) * n_rows_per_page, len(district_counts))
    
    table(ax, district_counts[start_row:end_row], loc="center", cellLoc="center")
    plt.suptitle(f"Large Dense Villages (LDV) Summary: {STATE_NAME}", fontsize=16, fontweight='bold')
    plt.title(f"District-wise LDV Counts (Page {idx+1} of {n_summary_pages})", fontsize=12, pad=20)
    plt.savefig(f"{temp_dir}/1_summary_page_{idx+1}.pdf")
    plt.close()

# 4. Create Table 2: Top 25 largest dense villages (by 2011 population)
top_villages = df_stats.sort_values(by='tot_p_11', ascending=False).head(25)
top_villages = top_villages.filter(items=['District_Name', 'Tehsil_Name', 'Area_Name', 'tot_p_11', 'density_11'])
top_villages.rename(columns={
    'District_Name': 'District',
    'Tehsil_Name': 'Tehsil',
    'Area_Name': 'Village Name',
    'tot_p_11': 'Population (2011)',
    'density_11': 'Density (per sq km)'
}, inplace=True)
top_villages.index = np.arange(1, len(top_villages) + 1)

fig, ax = plt.subplots(1, 1, figsize=(12, 8))
ax.xaxis.set_visible(False)
ax.yaxis.set_visible(False)
ax.set_frame_on(False)

table(ax, top_villages, loc="center", cellLoc="center")
plt.suptitle(f"Top 25 Largest Dense Villages in {STATE_NAME}", fontsize=16, fontweight='bold')
plt.title("Ranked by 2011 Population census", fontsize=12, pad=20)
plt.savefig(f"{temp_dir}/2_top_villages.pdf")
plt.close()

# 5. Plot Spatial Distribution Map
fig, ax = plt.subplots(1, figsize=(12, 10))
ax.set_title(f"Spatial Distribution of Large Dense Villages: {STATE_NAME}", fontsize=16, fontweight='bold')

# Read India State Boundaries to draw background border
try:
    india_states = gpd.read_file(HOME_DIR + "/cityapp/geoserver_data/india/india_states.gpkg")
    state_boundary = india_states[india_states.State_Code == int(STATE_LGD_CODE)]
    if not state_boundary.empty:
        state_boundary.plot(ax=ax, color='#eeeeee', edgecolor='#888888', linewidth=1.2)
except Exception as e:
    print(f"Could not load background state boundary: {e}")

# Plot LDV points
filtered_ldv.plot(ax=ax, markersize=12, color='#e05a47', alpha=0.7, label='Large Dense Villages')
ax.legend(loc='lower right')
ax.axis('off')

plt.savefig(f"{temp_dir}/3_spatial_map.pdf")
plt.close()

# 6. Merge PDFs
filelist = glob.glob(temp_dir + "/*.pdf")
filelist.sort()

merger = PdfWriter()
for pdf in filelist:
    print(f"Merging: {pdf}")
    merger.append(pdf)

output_report_path = HOME_DIR + "/cityapp/webapp/public/download_file/merged-pdf.pdf"
os.makedirs(os.path.dirname(output_report_path), exist_ok=True)
merger.write(output_report_path)
merger.close()

# 7. Cleanup temp files
for f in filelist:
    os.remove(f)

print("Processing complete. Merged PDF saved.")
