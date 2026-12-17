# Agricultural Crop Stress and Yield Risk (UC04)

KLU & Path3 | Team HUB13

AgriReview ranks crop plots by seven-day stress risk, estimates yield loss, and gives a field review queue within the 15% visit limit.

## Open the dashboard
- **Web page:** double-click `Dashboard/index.html`. It needs no Python and no server.
- **Streamlit app:** run these from this folder.
```
python -m venv .venv
.venv\Scripts\activate
pip install -r Dashboard/requirements.txt
cd Dashboard
streamlit run app.py
```

## Folders
| Folder | What is inside |
|---|---|
| `Code/` | The notebook and the two scripts that prepare the dashboard |
| `Outputs/` | Final results: cleaned data, review queue, metrics, error checks, sponsor report, limitations |
| `Dashboard/` | `index.html` and the Streamlit app. The app also reads the CSV files in `Outputs/`, so keep both folders together |

## Run the code again
1. Put the supplied file `UC04_Agriculture_Unclean_500k.json` in `Code/`. It is not included because it is 215 MB.
2. `pip install -r Code/requirements.txt`
3. Run **first**: all cells of `Code/UC04_Agriculture_ML_DL_Colab.ipynb`. Results are saved in `Outputs/`.
4. Run second: `python Code/prepare_data.py`. It updates `Dashboard/app_data/`.
5. Run third: `python Code/build_html.py`. It builds `Dashboard/index.html` from `Code/template.html`.

Steps 4 and 5 use the libraries in `Dashboard/requirements.txt`.

Field photo: U.S. Department of Agriculture, 20150707-FFAS-LSC-0308, public domain
(https://www.flickr.com/photos/41284017@N08/19848928045).
