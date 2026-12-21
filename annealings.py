import time
import streamlit as st
START = time.perf_counter()

def checkpoint(label: str) -> None:
    elapsed = time.perf_counter() - START
    st.write(f"[STARTUP] {elapsed:7.2f}s — {label}")

import matplotlib as mpl
# checkpoint('matplotlib - mpl')
import matplotlib.colors as mcolors
# checkpoint('matplotlib colors - mcolors')
import matplotlib.pyplot as plt
# checkpoint('matplotlib pyplot - plt')
import Assets.new_file_loader as ld
# checkpoint('File loader')
import Assets.find_and_int as fai
# checkpoint('Integrator')
import numpy as np
# checkpoint('Numpy')
import Assets.new_scalebar as sc
# checkpoint('scalebar')
import pandas as pd
# checkpoint('pandas')
from scipy.signal import savgol_filter
# checkpoint('savgol')
import plotly.graph_objects as go
# checkpoint('plotly - go')
import plotly.express as px
# checkpoint('plotly - express')
from matplotlib.colors import rgb2hex
from io import StringIO
import warnings
import json
import Assets.one_file_loader as ofl
# checkpoint('file loader')




def normalize_by_smallest_exponent(s: pd.Series):
    # Absolute values, excluding zeros and NaNs
    nonzero = s[s.ne(0)].abs().dropna()

    if nonzero.empty:
        return s.copy(), 0

    smallest = nonzero.min()

    # Scientific-notation exponent using NumPy
    exponent = int(np.floor(np.log10(smallest)))

    scale = 10.0 ** (-exponent)

    return s * scale, exponent


warnings.filterwarnings("ignore")


def serialize_state(state):
    exclude_keys = ['selected_key', 'loaded_save', 'state_file', 'up_files']
    serializable = {}
    for k, v in state.items():
        if k in exclude_keys:
            continue
        try:
            json.dumps(v)  # test serializability
            serializable[k] = v
        except TypeError:
            pass  # skip non-serializable objects
    return serializable


def hex_to_rgba(hex_color, alpha=0.3):
    r, g, b = mcolors.to_rgb(hex_color)
    return f"rgba({int(r*255)}, {int(g*255)}, {int(b*255)}, {alpha})"

def bigdata_to_csv(data_dict, selected_cols):
    # List to hold all DataFrames after renaming
    renamed_dfs = []
    group_size = len(selected_cols)
    # Process each dictionary entry
    for key, (df1, df2) in data_dict.items():
        # Rename columns with dictionary key prefix to avoid conflicts
        filter_df1 = df1[selected_cols]
        filter_df2 = df2[selected_cols]
        filter_df1 = filter_df1.add_prefix(f"{key}_")
        filter_df2 = filter_df2.add_prefix(f"{key}_").add_suffix("_ref")
        pad_row = [None] * group_size
        int_limits_row = [None] * group_size
        int_limits_row[0] = st.session_state[f'regs_{key}'][0]
        int_limits_row[1] = st.session_state[f'regs_{key}'][1]
        padded_df1 = pd.DataFrame([pad_row, int_limits_row, pad_row], columns = filter_df1.columns)
        padded_df2 = pd.DataFrame([pad_row, pad_row, pad_row], columns = filter_df2.columns)
        filter_df1 = pd.concat([padded_df1, filter_df1], ignore_index=True, axis=0)
        filter_df2 = pd.concat([padded_df2, filter_df2], ignore_index=True, axis=0)
        # Store in list for final concatenation
        renamed_dfs.append(filter_df1)
        renamed_dfs.append(filter_df2)

    # Concatenate all DataFrames horizontally (axis=1)
    final_df = pd.concat(renamed_dfs, axis=1)

    new_order = []
    
    for i in range(0, len(final_df.columns), group_size):
        group = list(final_df.columns[i:i+group_size])
        # st.write(group)
        reordered = sorted(group, key=lambda col: 'Heat Flow' in col)
        new_order.extend(reordered)

    final_df = final_df[new_order]
    final_df_copy = final_df

    # Convert final DataFrame to CSV format
    output = StringIO()
    final_df.to_csv(output, index=False)

    # Get CSV content
    csv_string = output.getvalue()
    output.close()
    return csv_string

#  Set layout to wide screen
#st.set_page_config(layout="wide")

def common_substrings(strings):
    if not strings:
        return []
    
    shortest = min(strings, key=len)
    substrings = {shortest[i:j] for i in range(len(shortest)) for j in range(i+1, len(shortest)+1)}
    common = {s for s in substrings if all(s in string for string in strings)}
    maximal = {s for s in common if not any(s in other for other in common if s != other)}
    
    return sorted(maximal, key=lambda s: strings[0].index(s))


def annealings():


    st.set_page_config(page_title = "🥄", page_icon="./static/icons/Tab.ico", layout = "wide")
    #   Define figures and axis for the plots


    fig = go.Figure()

    #   Create the three main columns - one for main controls, one for the plots
    #       and one last one for the integrals plot and some adicional controls
    

    ctr_panel, temps_load = st.columns([1, 2.7])

    #   Set some of the controls from the first column. load_cutoff is position of first data point to load,
    #       margin_step is a percent of separation between curves, int_dif_th is threshold for integration,
    #       rest are self-explanatory

    with ctr_panel:
        with st.expander("Save States", expanded=True):
            
            state_json = json.dumps(serialize_state(st.session_state), indent=2)
            if 'chip_name' in st.session_state:
                save_name = st.session_state['chip_name'] + 'save_state.json'
            else:
                save_name = 'unknown_save_state.json'
            # _, save, _ = st.columns([.7,1,.3])
            files, load = st.columns(2, vertical_alignment='center')
            with st.container(horizontal=True, horizontal_alignment="center"):
                st.download_button(
                    "💾 Save state",
                    state_json,
                    file_name=save_name,
                    mime="application/json"
                        )
            with files:
                files = st.file_uploader(
                    "Upload files",
                    accept_multiple_files=True,
                    type=["txt"],
                    key='up_files'
                    # label_visibility="collapsed",
                        )

            with load:
                uploaded_save_state = st.file_uploader("Load state", type="json", key='state_file')

            if uploaded_save_state and 'loaded_save' not in st.session_state:
                loaded_state = json.load(uploaded_save_state)

                for k, v in loaded_state.items():
                    st.session_state[k] = v
                # Clear the uploaded file
                del st.session_state["state_file"]
                with load:
                    st.success("State restored")
                st.session_state['loaded_save'] = True
                # st.rerun()
        



            eje_x = st.selectbox("x axis", ["Tr", "Ts", "t"])

            load_start, load_end = st.columns(2, vertical_alignment='center')
            if eje_x == "t":
                with load_start:
                    load_begin = st.number_input(
                        "Start at " + eje_x, value=0.006, step=0.001, format="%.3f"
                    )
                with load_end:
                    load_fin = st.number_input(
                        "End at " + eje_x, value=0.260, step=0.001, format="%.3f"
                    )
            else:
                with load_start:
                    load_begin = st.number_input(
                        "Start at " + eje_x, value=-67.0, format="%.1f"
                    )
                with load_end:
                    load_fin = st.number_input(
                        "End at " + eje_x, value=425.0, format="%.1f"
                    )

            int_dif_th = 0.0
            scalebar_scale = st.slider(
                "scalebar scale", min_value=0.1, max_value=2.0, value=1.0, step=0.05
            )
        with st.expander("Colors", expanded=False):
            ref, main1, main2, main3 = st.columns(4, vertical_alignment='center')
            # with col:
            #     main_color = st.color_picker(
            #         "Curve",
            #         value="#2ca50b",
            #         key="main_color",
            #         # on_change=update_color,
            #     )
            with ref:
                ref_color = st.color_picker(
                    "Ref",
                    value="#4B4B4B",
                    key="ref_color",
                    # on_change=update_ref,
                )
            with main1:
                shade_color = st.color_picker(
                    "Start",
                    value="#1B65CF",
                    key="shade_color",
                    # on_change=update_shade,
                )
            with main2:
                shade_color2 = st.color_picker(
                    "Mid",
                    value="#9A79A2",
                    key="shade_color_2",
                    # on_change=update_shade,
                )

            with main3:
                shade_color3 = st.color_picker(
                    "End",
                    value="#E82626",
                    key="shade_color_3",
                    # on_change=update_shade,
                )

    
    if eje_x == "t":
        norm_lims_default = [0.21, 0.245]
    else:
        norm_lims_default = [340.0, 410.0]
    #   Everything in a try to avoid errors from no files in first run
    # is not None:
    # if 'close_bubble' not in st.session_state:
    #     st.session_state['close_bubble'] = False
    try:
        # Extract file contents and names
        if len(files) > 1:
            file_hashes = []
            file_contents = []
            file_names = []
            for uploaded_file in files:
                file_hash, file_content = ld.compute_file_hash(uploaded_file)
                file_hashes.append(file_hash)
                file_contents.append(file_content)  # Store file content
                file_names.append(uploaded_file.name)  # Store file name separately
            #   Scan file names for relevant info and load them as dictionary with tuples dataframes.
            #   The first dataframe (big_data[Ta][0])
            #   contains data for Ta measurement and the second element (big_data[Ta][1]) is the reference.
            temps, big_data, chip_name = ld.load_files(
                file_contents, file_names, [load_begin, load_fin], eje_x
            )

            # st.write(big_data[temps[0]][0])
        elif len(files) == 1:
            chip_name, n_temps, segments = ofl.segmentation(files)
            with temps_load:
                temps = ofl.find_temps(files[0].name, n_temps)
            big_data = ofl.get_big_data(segments, temps, eje_x, load_begin, load_fin, ctr_panel)

        if 'chip_name' in st.session_state:
            if st.session_state['chip_name'] != chip_name:
                with load:
                    st.warning('Different chip data loaded')
        st.session_state['chip_name'] = chip_name

        # common_substring = common_substrings(file_names)
        # # st.write(common_substring)
        # if common_substring != []:
        #     chip_name = common_substring[0]
        # else:
        #     chip_name = 'Unknown_Chip'
        #   Initialize session state for each Ta to store the delta
        #for i in temps:
            # key_name = f'delta_{i}'
            # if key_name not in st.session_state:
            #    st.session_state[key_name] = 0.  # Initial value for each key
            #if f"slider_value_{i}" not in st.session_state:
            #    st.session_state[f"slider_value_{i}"] = 0.0
        if 'closed_bubble' in st.session_state:
            if not st.session_state['closed_bubble']:
                raise KeyboardInterrupt
        
        with temps_load:
            graf, inte = st.columns([2, 2], vertical_alignment='center')
        if "selected_key" not in st.session_state:
            st.session_state.selected_key = temps[0]
        #   Initialize list to store integral results
        ints = []
        #   Create MODIFY mode checkbox
        cmap = mpl.colors.LinearSegmentedColormap.from_list(
            'unevently divided', [(0, shade_color), (.5, shade_color2), (1, shade_color3)])
        
        cmap_min = min(temps)
        cmap_max = max(temps)
        norm = mcolors.Normalize(vmin=cmap_min, vmax=cmap_max)
        color_dict = {}
        for v in temps:
            color = cmap(norm(v))  # normalize → map to color
    
            color = mcolors.to_hex(color)
            color_dict[v] = color
        with ctr_panel:
            with st.container(horizontal=True, horizontal_alignment="center"):
                mode = st.radio("mode", ["FULL", "MODIFY"], horizontal=True, label_visibility="collapsed")
        if mode == 'FULL':
            with inte:
                
                # FULL_dif, reverse_col, grid_col= st.columns(3)
                # show_temps_col, show_scale_col= st.columns(2)
                with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment='center'):
                    st.columns(1)
                    # with reverse_col:
                    reverse_temp = st.checkbox('Flip')
                    # with grid_col:
                    toggle_grid = st.checkbox('Grid')
                    # with FULL_dif:
                    show_full_dif = st.checkbox('Dif')
                    st.columns(1)
                with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment='center'):
                    st.columns(1)
                    # with show_temps_col:
                    label_temps = st.checkbox('Label', value = 1)
                    # with show_scale_col:
                    show_scale = st.checkbox('Scale', value = 1)
                    st.columns(1)
                max_margin_step = 100 #if not show_full_dif else 50
                min_margin_step = - 10 #if not show_full_dif else -30
                # margin_scaler = 100 if not show_full_dif else 10
                
                margin_step = (
                    st.slider("margin_step", min_value=min_margin_step, max_value=max_margin_step, value=10) / 10
                                )

        for i in temps:
            default_delta = - np.median((big_data[i][0]["Heat Flow"] - big_data[i][1]["Heat Flow"]).dropna()) * 10 / big_data[i][0]["Heat Flow"].max() 
            # st.write(f'default_delta for {i}: {default_delta}')
            if f'auto_delta_{i}' not in st.session_state:
                st.session_state[f"auto_delta_{i}"] = True
            
            if f"new_delta_{i}" not in st.session_state:
                # default_delta = np.median(big_data[int(Ta)][0]["Heat Flow"] - big_data[int(Ta)][1]["Heat Flow"])
                st.session_state[f"new_delta_{i}"] = default_delta
                
            if f"delta_{i}" not in st.session_state:
                # default_delta = np.median(big_data[int(Ta)][0]["Heat Flow"] - big_data[int(Ta)][1]["Heat Flow"])
                st.session_state[f"delta_{i}"] = default_delta
        
            if st.session_state[f"new_delta_{i}"] != default_delta:
                st.session_state[f"delta_{i}"] = st.session_state[f"new_delta_{i}"]

            if f"delta_{i}" in st.session_state:
                #   Apply delta modification to all curves
                big_data[i][0]["Heat Flow"] += (st.session_state[f"delta_{i}"] / 10) * big_data[i][0]["Heat Flow"].max()

            # for i in temps:
            # if mode != 'FULL':
            #     for i in temps:
            if "x_change_check" not in st.session_state:
                st.session_state["x_change_check"] = "easteregg"


            #   Initialize session_state with the auto-generated limits
            regs_label = "regs_" + str(i)
            if regs_label not in st.session_state or st.session_state["x_change_check"] != eje_x:
                
                #   Find auto-limits for integration
                
                try:
                    left, right = fai.find_int_region(
                        big_data[i],
                        int_dif_th
                        * (big_data[i][0]["Heat Flow"] - big_data[i][1]["Heat Flow"]).max(),
                        "Heat Flow",
                    )
                except:
                    st.write(big_data[i])
                
                try:
                    st.session_state["regs_" + str(i)] = [
                        big_data[i][0][eje_x][left],
                        big_data[i][0][eje_x][right],
                    ]
                except:
                    with ctr_panel:
                        st.warning(f'Integration limit for Ta = {i} are bad :(')
                    st.session_state["regs_" + str(i)] = [
                        big_data[i][0][eje_x].iloc[0],
                        big_data[i][0][eje_x].iloc[-1],
                    ]
                
                if i == temps[-1]:
                    st.session_state["x_change_check"] = eje_x
            #st.session_state[f"int_limits_{i}"] = st.session_state["regs_" + str(i)]
            #st.session_state["regs_" + str(i)] = st.session_state[f"int_limits_{i}"]
        

        
        if mode == "MODIFY":

            #   Create selectbox to select curve to modify
            #selected_keys = st.session_state.selected_key  # Retrieve the selected key
            with ctr_panel:
                Ta = st.selectbox(
                    "Select Ta to modify", [i for i in temps], key="selected_key"
                )
            
            
            # if 'current_Ta' not in st.session_state:
            #     st.session_state['current_Ta'] = Ta
            # if 'Ta_change' not in st.session_state:
            #     st.session_state['Ta_change'] = False


            # if Ta != st.session_state['current_Ta']:
            #     st.session_state['Ta_change'] = True
            #     st.session_state['current_Ta'] = Ta
            # else:
            #     st.session_state['Ta_change'] = False



            # if f'has_changed_{Ta}' not in st.session_state:
            #     st.session_state[f'has_changed_{Ta}'] = True
                
            # if st.session_state[f"new_delta_{Ta}"] != default_delta:
            #     st.session_state[f"delta_{Ta}"] = st.session_state[f"new_delta_{Ta}"]
            #     st.session_state[f'has_changed_{Ta}'] = False
            #     st.session_state[f'load_{i}'] = True
            # elif st.session_state['Ta_change']:
            #     st.session_state[f"new_delta_{Ta}"] = st.session_state[f"delta_{Ta}"]
                

            # elif not st.session_state['Ta_change'] and st.session_state[f"delta_{Ta}"] != st.session_state[f"new_delta_{Ta}"]:
            #     st.session_state[f"delta_{Ta}"] = st.session_state[f"new_delta_{Ta}"]


            # else:
            #     st.write(st.session_state[f"new_delta_{Ta}"] != st.session_state[f"new_delta_{Ta}"],
            #              st.session_state[f"delta_{Ta}"], st.session_state[f"new_delta_{Ta}"])
            # st.write(st.session_state[f'load_{Ta}'])
            # if not st.session_state[f'auto_delta_{Ta}']:
            
            
            with ctr_panel:
                current_delta = st.slider(
                    f"Set the delta of Ta = {Ta}",
                    min_value=-.5,
                    max_value=.5,
                    key=f"new_delta_{Ta}",
                    value=st.session_state[f"delta_{Ta}"],
                    step = .001
                )
            # if st.session_state[f"new_delta_{Ta}"] != st.session_state[f"delta_{Ta}"]:
            #     big_data[Ta][0]["Heat Flow"] += (st.session_state[f"delta_{i}"] / 10) * big_data[i][0]["Heat Flow"].max()
            # else:
            #     st.session_state[f"delta_{Ta}"] = auto_delta
                #st.write(st.session_state[f"delta_{Ta}"])
            #   INTEGRATION LOOP

        # for i in temps:
        #     if f"delta_{i}" in st.session_state and :
        #         #   Apply delta modification to all curves
        #         big_data[i][0]["Heat Flow"] += (st.session_state[f"delta_{i}"] / 10) * big_data[i][0]["Heat Flow"].max()
        if mode=='MODIFY':

            if f'new_lims_{Ta}' not in st.session_state:
                st.session_state[f'new_lims_{Ta}'] = st.session_state["regs_" + str(Ta)]
            st.session_state["regs_" + str(Ta)] = st.session_state[f'new_lims_{Ta}']
            with ctr_panel:
                slider_limits = st.slider(
                    "Integration limits",
                    min_value=big_data[int(Ta)][0][eje_x].min(),
                    max_value=big_data[int(Ta)][0][eje_x].max(),
                    value=st.session_state["regs_" + str(Ta)],
                    key=f'new_lims_{Ta}',
                    step=(
                        big_data[int(Ta)][0][eje_x].max()
                        - big_data[int(Ta)][0][eje_x].min()
                    )
                    / 500,
                )            
            with ctr_panel:
                #   Check if you want to show difference plot
                # show, smooth = st.columns(2, vertical_alignment='center')
                # with show:
                with st.container(horizontal=True, horizontal_alignment='center', vertical_alignment='center'):
                    st.columns(1)
                    show_dif = st.checkbox("Show dif")
                # with smooth:
                    smooth_dif = st.checkbox("Smooth")
                    st.columns(1)
                # with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
                #     st.columns(1)
                #     st.checkbox("a"); st.checkbox("b"); st.checkbox("c")
                #     st.columns(1)
                if mode == 'MODIFY':
                    dif = big_data[int(Ta)][0]["Heat Flow"] - big_data[int(Ta)][1]["Heat Flow"]
                    # st.write(dif)
                #   Difference plot controls in two columns (30% width for scale and 70% for position)
                scale, delta = st.columns([0.3, 0.7], vertical_alignment='center')
                if show_dif:
                    with scale:
                        dif_scale = st.text_input("difference scale", value="1")
                    with delta:
                        dif_delta = st.slider(
                            "dif delta",
                            max_value=1.0,
                            min_value=0.0,
                            value=0.9,
                            key="dif_delta_key",
                        )
                    raw_dif_string = "\n".join(
                        f"{index},{row}"
                        for index, row in zip(big_data[int(Ta)][0][eje_x], dif)
                    )
                    
                    raw_dif_filename = f'{chip_name}_{Ta}_dif.csv'

                    st.download_button(label= "download raw diff",
                                        data = raw_dif_string,
                                        file_name=raw_dif_filename,
                                        mime="text/csv")
                    
                if smooth_dif:
                    with scale:
                        smooth_poly = st.number_input("Polynomial order", value=2)
                    with delta:
                        smooth_window = st.slider(
                                "smooth window",
                                max_value=int(len(dif)*.5),
                                min_value=2,
                                value=100,
                                key="smooth_window",
                            )
                    if smooth_dif:
                        dif = savgol_filter(dif, smooth_window, smooth_poly)
                #   Calculate difference between curves
                # st.write(Ta, type(Ta))
                #   Divide into three columns: one for each color to define
                # col, ref, shading = st.columns(3)
                #   Create color pickers in each column for each color

            for i in temps:
                        #   Find indices of integration limit in the DataFrame
                indices = big_data[i][0][eje_x][
                    (big_data[i][0][eje_x] >= st.session_state["regs_" + str(i)][0])
                    & (big_data[i][0][eje_x] <= st.session_state["regs_" + str(i)][1])
                ].index
                
                start_idx = big_data[i][0].index[0]
                y_dif = (big_data[i][0]["Heat Flow"]
                    - big_data[i][1]["Heat Flow"])
                if smooth_dif:
                    y_dif = savgol_filter(y_dif, smooth_window, smooth_poly)

                else:
                    y_dif = np.array(y_dif)

                y_dif_integrated = y_dif[indices.min()-start_idx: indices.max()-start_idx]
          
                    # nan_indices = y.index[y.isna()].tolist()
                    # y_clean = y.dropna()

                x = np.array(big_data[i][0]['t'])[indices.min()-start_idx: indices.max()-start_idx]
                #x_clean = x[~y.isna()]
                ints.append([i, np.trapezoid(y_dif_integrated, x)])
                intsdf = pd.DataFrame(ints, columns=["temps", "enthalpies"])


            # color_list = [main_color, ref_color]
            fill_type = ["tonexty", None]
            width = [2, 1.5]
        
        

            x_max = st.session_state["regs_" + str(Ta)][1]
            x_min = st.session_state["regs_" + str(Ta)][0]
            for i in [1, 0]:
                line_c = color_dict[Ta] if i==0 else ref_color
                #st.write(i, fill_type[i])
                fig.add_trace(
                    go.Scatter(
                        x=big_data[int(Ta)][i][eje_x],
                        y=big_data[int(Ta)][i]["Heat Flow"],
                        #line_color=color_list[i],
                        # fill=fill_type[i],
                        # fillcolor=shade_color,
                        mode="lines",
                        line = dict(color = line_c, width=width[i]),
                    )
                )
                if i==0:
                    fig.add_annotation(
                        x=big_data[int(Ta)][i][eje_x].iloc[-1]
                        * 1.1,  # x position of the last point
                        y=big_data[int(Ta)][i]["Heat Flow"].iloc[
                            -1
                        ],  # y position of the last point
                        text=f'{Ta} °C',  # The text you want to display
                        showarrow=False,  # Optionally show an arrow pointing to the last point
                        arrowhead=2,  # Customize the arrowhead
                        ax=20,
                        ay=-20,  # Adjust the position of the annotation
                        font=dict(
                            size=18, color=line_c, family = 'Arial'
                        ),  # Customize the appearance of the text
                    )
                #   Plot integration limits
                fig.add_vline(
                    x=st.session_state["regs_" + str(Ta)][i],
                    line_dash="dash",
                    line_color="red",
                )
            for i in [1,0]:
                integration_mask = (big_data[int(Ta)][i][eje_x] >= x_min) & (big_data[int(Ta)][i][eje_x] <= x_max)
                line_c= color_dict[Ta] if i==0 else ref_color
                fig.add_trace(
                    go.Scatter(
                        x=big_data[int(Ta)][i][eje_x][integration_mask],
                        y=big_data[int(Ta)][i]["Heat Flow"][integration_mask],
                        fill=fill_type[i],
                        fillcolor=hex_to_rgba(line_c),
                        mode="lines",
                        line=dict(color=line_c, width=width[i]),
                    )
                )
            #   Plot difference
            if show_dif:
                
                if len(big_data[int(Ta)][0][eje_x]) == len(dif):
                    integration_mask = (big_data[int(Ta)][0][eje_x] >= x_min) & (big_data[int(Ta)][0][eje_x] <= x_max)
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][0][eje_x],
                            y=float(dif_scale) * dif
                            + dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min()),
                            mode="lines",
                            
                            line=dict(color='red', width=1.5),
                        )
                    )
                    fig.add_hline(y = dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min()))
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][0][eje_x][integration_mask],
                            y=[dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min())]*len(big_data[int(Ta)][0][eje_x][integration_mask]),
                            mode="lines",
                            
                            line=dict(color=color_dict[Ta], width=0),
                        )
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][0][eje_x][integration_mask],
                            y=float(dif_scale) * dif[integration_mask]
                            + dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min()),
                            mode="lines",
                            fill = 'tonexty',
                            fillcolor = hex_to_rgba("#e32525"),
                            line=dict(color="#e32525", width=0),
                        )
                    )

                else:
                    integration_mask = (big_data[int(Ta)][1][eje_x] >= x_min) & (big_data[int(Ta)][1][eje_x] <= x_max)
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][1][eje_x],
                            y=float(dif_scale) * dif
                            + dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min()),
                            mode="lines",
                            line=dict(color='red', width=1.5),
                        )
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][1][eje_x][integration_mask],
                            y=[dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min())]*len(big_data[int(Ta)][1][eje_x][integration_mask]),
                            mode="lines",
                            line=dict(color=color_dict[Ta], width=0),
                        )
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=big_data[int(Ta)][1][eje_x][integration_mask],
                            y=float(dif_scale) * dif[integration_mask]
                            + dif_delta * np.abs(big_data[int(Ta)][0]["Heat Flow"].min()),
                            mode="lines",
                            fill = 'tonexty',
                            fillcolor = hex_to_rgba("#e32525"),
                            line=dict(color="#e32525", width=0),
                        )
                    )
        #except ValueError:
        #    st.write(
        #        i,
        #        "Error with int limits",
        #        big_data[i][0]["Heat Flow"][indices.min() : indices.max()]
        #        - big_data[i][1]["Heat Flow"][indices.min() : indices.max()],
        #    )
        #except TypeError:
        #    with ctr_panel:
        #        st.write(i, "Modify integral limits")

        
        if mode == "MODIFY":
            lower_y = (
                min(ints, key=lambda x: x[1])[1] - 0.5 * max(ints, key=lambda x: x[1])[1]
            )
            upper_y = (
                max(ints, key=lambda x: x[1])[1] + 0.5 * max(ints, key=lambda x: x[1])[1]
            )
            # cmap = plt.get_cmap("Blues")
            # colors = np.linspace(0.3, 1, len(temps))
            # color = []
            # for i in range(len(temps)):
            #     color = cmap(colors[i])
            #     ints[i].append(str(rgb2hex(color)))
            intsdf = pd.DataFrame(ints, columns=["temps", "enthalpies"])#, "cols"])
            intsdf['sci_enths'], expon = normalize_by_smallest_exponent(intsdf['enthalpies'])
            fig2 = px.scatter(intsdf, x="temps", y="sci_enths")
            fig2.update_traces(marker=dict(color=list(color_dict.values()), size=150))

            fig2.update_xaxes(
                title_text='Temperature / °C',
                showline=True,
                linecolor = 'black',
                ticks='inside',
                tickcolor='black',
                mirror = 'all',
                minor=dict(ticklen=2, ticks='inside'))
            fig2.update_yaxes(
                title_text = f"ΔH / 10<sup>{expon}</sup> mJ",
                tickformat="%d",        # scientific notation
                exponentformat="power",  # shows as 10^n instead of e notation
                showexponent="all",       # or "first" for cleaner look
                showgrid = False,
                showline=True,
                linecolor = 'black',
                ticks='inside',
                tickcolor='black',
                mirror = 'all',
                minor=dict(ticklen=2, ticks='inside'))
            fig2.update_layout(showlegend=False, autosize=False, margin=dict(l=10, r=10, t=10, b=10),height = 430, width = 450,
                paper_bgcolor="rgba(0,0,0,0)",  # outside the axes
                plot_bgcolor="rgba(0,0,0,0)",    # inside the axes
                xaxis=dict(
                    title=dict(
                        font=dict(size=20, color="black", family = 'Arial')
                    ),
                    tickfont=dict(size=18, color="black"),
                   
                ),
                yaxis=dict(
                    title=dict(
                        font=dict(size=20, color="black", family = 'Arial')
                    ),
                    tickfont=dict(size=18, color="black")
                )
            )
            # ax2.plot(temps[i], ints[i][1], "o", color = color)
            yaxis_range = [
                min(min(big_data[Ta][0]["Heat Flow"]), min(big_data[Ta][1]["Heat Flow"]))
                * 0.98,
                np.abs(max(max(big_data[Ta][0]["Heat Flow"]), max(big_data[Ta][1]["Heat Flow"])))
                * 1.01,
            ]
        # if mode == "NORMALIZE":
        #     #   Set plotting limits
        #     lower_y, upper_y = -0.1, 0.4
        #     yaxis_range = [
        #         min(
        #             min(big_data[temps[-1]][0]["Heat Flow"]),
        #             min(big_data[temps[-1]][1]["Heat Flow"]),
        #         )
        #         * 0.98,
        #         max(
        #             max(big_data[temps[-1]][0]["Heat Flow"]),
        #             max(big_data[temps[-1]][1]["Heat Flow"]),
        #         )
        #         * 1.01,
        #     ]
        #     with ctr_panel:
        #         norm_lims = st.slider(
        #             "norm limits",
        #             min_value=big_data[temps[-1]][1][eje_x].min(),
        #             max_value=big_data[temps[-1]][1][eje_x].max(),
        #             value=norm_lims_default,
        #             key="norm_lims_key",
        #             step=(
        #                 big_data[temps[-1]][1][eje_x].max()
        #                 - big_data[temps[-1]][1][eje_x].min()
        #             )
        #             / 100.0,
        #             format = '%.4f'
        #         )
        #     fig.add_trace(
        #         go.Scatter(
        #             x=big_data[temps[-1]][1][eje_x],
        #             y=big_data[temps[-1]][1]["Heat Flow"],
        #             mode="lines",
        #         )
        #     )
        #     for i in [0, 1]:
        #         fig.add_vline(x=norm_lims[i], line_color="blue", line_dash="dash")
        #     filtered_series = big_data[temps[-1]][1][eje_x][
        #         (big_data[temps[-1]][1][eje_x] >= norm_lims[0]) &
        #         (big_data[temps[-1]][1][eje_x] <= norm_lims[1])
        #     ]
        #     start_index = big_data[temps[-1]][1][eje_x].index[0]
        #     norm_indices = filtered_series.index 
        #     #st.write(big_data[temps[-1]][1][eje_x].index)
        #     try:
        #         m = (
        #             big_data[temps[-1]][1]["Heat Flow"][norm_indices.max()]
        #             - big_data[temps[-1]][1]["Heat Flow"][norm_indices.min()]
        #         ) / (
        #             (
        #                 big_data[temps[-1]][1][eje_x][norm_indices.max()]
        #                 - big_data[temps[-1]][1][eje_x][norm_indices.min()]
        #             )
        #         )
        #         b = (
        #             big_data[temps[-1]][1]["Heat Flow"][norm_indices.min()]
        #             - m * big_data[temps[-1]][1][eje_x][norm_indices.min()]
        #         )
        #         norm_ref = (
        #             b
        #             + m
        #             * big_data[temps[-1]][1]["t"][norm_indices.min() - start_index: norm_indices.max() - start_index]
        #         )
        #         norm_value = np.trapezoid(
        #             big_data[temps[-1]][1]["Heat Flow"][
        #                 norm_indices.min() - start_index : norm_indices.max() - start_index
        #             ]
        #             - norm_ref,
        #             big_data[temps[-1]][0]["t"][norm_indices.min() - start_index : norm_indices.max() - start_index],
        #         )
        #         if eje_x == 't':
        #             fig.add_trace(
        #                 go.Scatter(
        #                     x=big_data[temps[-1]][1]["t"][norm_indices.min() - start_index : norm_indices.max() - start_index],
        #                     y=norm_ref,
        #                     mode="lines",
        #                     )
        #                 )
        #         cmap = plt.get_cmap("Blues")
        #         colors = np.linspace(0.3, 1, len(temps))
        #         for i in range(len(temps)):
        #             color = cmap(colors[i])
        #             ints[i].append(str(rgb2hex(color)))
        #         intsdf = pd.DataFrame(ints, columns=["temps", "enthalpies", "cols"])
        #         intsdf["enthalpies"] = intsdf["enthalpies"] / norm_value
        #         fig2 = px.scatter(intsdf, x="temps", y="enthalpies")
        #         fig2.update_traces(marker=dict(color=intsdf["cols"]))
        #         fig2.update_layout(showlegend=False)
        #         fig2.update_layout(yaxis_range=[-0.1, 0.4])
        #     except KeyError:
        #         st.write("set Tm limits")
        if mode == "FULL":
            #   Code for MAIN plot with all the curves
            #   Define the margin using the previously defined margin_step by multiplying the step times
            #   the difference between max and min of first curve
            # st.write(big_data[temps[0]][1])
            with inte:
                #   Check if you want to show difference plot
                if show_full_dif:
                    dif_df = pd.DataFrame()
                    for i in temps:
                        # indices = big_data[i][0][eje_x][
                        # (big_data[i][0][eje_x] >= st.session_state["regs_" + str(i)][0])
                        # & (big_data[i][0][eje_x] <= st.session_state["regs_" + str(i)][1])
                        # ].index
                        # start_idx = big_data[i][0].index[0]
                        full_y_dif = (big_data[i][0]["Heat Flow"]
                            - big_data[i][1]["Heat Flow"])

                            # nan_indices = y.index[y.isna()].tolist()
                            # y_clean = y.dropna()
                        if len(np.array(big_data[i][0][eje_x])) > len(dif_df):
                            dif_df = dif_df.reindex(range(len(np.array(big_data[i][0][eje_x]))))
                        dif_df[f'{eje_x}_{i}'] = pd.Series(np.array(big_data[i][0][eje_x]))
                        
                        dif_df[f'dif_{i}'] = pd.Series(np.array(full_y_dif))
                        
                    # show, smooth = st.columns(2)
                    dif_df = dif_df.dropna().reindex()
                        # dif_df[f'dif_{i}'] = dif_df[f'dif_{i}'].dropna()
                        # dif_df[f'{eje_x}_{i}'] = dif_df[f'{eje_x}_{i}'].dropna()
                    # with smooth:
                    smooth_dif = st.checkbox("Smooth dif")
                    
                    # dif = big_data[int(Ta)][0]["Heat Flow"] - big_data[int(Ta)][1]["Heat Flow"]
                    #   Difference plot controls in two columns (30% width for scale and 70% for position)
                    scale, delta = st.columns([0.3, 0.7], vertical_alignment='center')

                    if smooth_dif:
                        with scale:
                            smooth_poly = st.number_input("Polynomial order", value=2)
                        with delta:
                            smooth_window = st.slider(
                                    "smooth window",
                                    max_value=int(len(dif_df[f'dif_{temps[0]}'])*.5),
                                    min_value=2,
                                    value=100,
                                    key="smooth_window",
                                )
                        if smooth_dif:
                            for i in temps:
                                dif_df[f'dif_{i}'] = savgol_filter(dif_df[f'dif_{i}'], smooth_window, smooth_poly)
     
                               

            # margin = max([margin_step * (
            #     float(big_data[i][1]["Heat Flow"].max())
            #     - float(big_data[i][1]["Heat Flow"].min())
            # ) for i in temps]) if not show_full_dif else max([margin_step * (
            #     float(dif_df[f'dif_{i}'].max())
            #     - float(dif_df[f'dif_{i}'].min())
            # ) for i in temps])
            all_margins = []
            #   move down relative to the previous curve, so the loop starts with the second curve and moves
            for i in range(1, len(big_data)):
                #   Calculate the difference between consecutive Ta curves - the minimum separation required
                dif = max(abs(
                    big_data[temps[i]][0]["Heat Flow"]
                    - big_data[temps[i - 1]][0]["Heat Flow"]
                ).max(),
                abs(
                    big_data[temps[i]][1]["Heat Flow"]
                    - big_data[temps[i - 1]][1]["Heat Flow"]
                ).max(),
                abs(
                    big_data[temps[i]][0]["Heat Flow"]
                    - big_data[temps[i - 1]][1]["Heat Flow"]
                ).max(),
                abs(
                    big_data[temps[i]][1]["Heat Flow"]
                    - big_data[temps[i - 1]][0]["Heat Flow"]
                ).max(),)
                all_margins.append(dif)
            # if reverse_temp:
            if len(temps) > 1:

                dif = max(all_margins) if not show_full_dif else max([np.abs(max(dif_df[f'dif_{temps[i]}']
                                                                        - (dif_df[f'dif_{temps[i-1]}'])))
                                                                    for i in range(1, len(temps))])
            else:
                dif = 0
            # else:
            #     dif = max(all_margins) if not show_full_dif else max([margin_step * (
            #                                         abs(float(dif_df[f'dif_{temps[i]}'].max())
            #                                         - float(dif_df[f'dif_{temps[i+1]}'].min()))
            #                                     ) for i in range(len(temps)-1)])
            # st.write(dif)
            margin = margin_step * dif
            # st.write(dif, margin)
            for i in range(1, len(big_data)):
                if not reverse_temp:
                    #   Move both main and reference curves down by
                    big_data[temps[i]][0]["Heat Flow"] -= (dif + margin)*i
                    big_data[temps[i]][1]["Heat Flow"] -= (dif + margin)*i
                else:
                    #   Shift curve up
                    big_data[temps[i]][0]["Heat Flow"] += (dif + margin)*i
                    big_data[temps[i]][1]["Heat Flow"] += (dif + margin)*i
            if show_full_dif:
                for i, t in enumerate(temps[1:]):
                    if not reverse_temp:
                        dif_df[f'dif_{t}'] -= (dif + margin) * (i+1)
                    else:
                        dif_df[f'dif_{t}'] += (dif + margin) * (i+1)
            if not show_full_dif:
                yaxis_range = [
                    min(
                        min(big_data[temps[-1]][0]["Heat Flow"]),
                        min(big_data[temps[-1]][1]["Heat Flow"]),
                    )
                    * 0.98,
                    max(
                        max(big_data[temps[0]][0]["Heat Flow"]),
                        max(big_data[temps[0]][1]["Heat Flow"]),
                    )
                    * 1.01,
                ] if not reverse_temp else [
                    min(
                        min(big_data[temps[0]][0]["Heat Flow"]),
                        min(big_data[temps[0]][1]["Heat Flow"]),
                    )
                    * 0.98,
                    max(
                        max(big_data[temps[-1]][0]["Heat Flow"]),
                        max(big_data[temps[-1]][1]["Heat Flow"]),
                    )
                    * 1.01,]
            else:
                yaxis_range = [
                    min(dif_df[f'dif_{temps[-1]}']
                    )
                    * 0.98,
                    max(dif_df[f'dif_{temps[0]}']
                    )
                    * 1.01
                ] if not reverse_temp else [
                    min(dif_df[f'dif_{temps[0]}']
                    )
                    * 0.98,
                    max(dif_df[f'dif_{temps[-1]}']
                    )
                    * 1.01]
            with inte:

                if not show_full_dif:
                    # Define all possible column keys
                    column_keys = ['Index', 't', 'Tr', 'Ts', 'Heat Flow']

                    selected_columns = st.multiselect(
                        "Select columns to download:",
                        options=column_keys,
                        default=['Tr', 'Heat Flow']  # all selected by default
                                        )
                    if len(selected_columns)<2:
                        st.warning('SELECT AT LEAST 2 COLUMNS')
                        selected_columns = column_keys
                    # Filter columns whose name contains any of the selected keys
                    data_csv_string = bigdata_to_csv(big_data, selected_cols=selected_columns)
                    FULL_dwl_name = f"{chip_name}data.csv"
                else:
                    csv_buffer = StringIO()
                    dif_df.to_csv(csv_buffer, index=False)
                    data_csv_string = csv_buffer.getvalue()
                    FULL_dwl_name = f"{chip_name}difference.csv"
                st.download_button(
                        label="Download CSV",
                        data=data_csv_string,
                        file_name=FULL_dwl_name,       #   Chip names in downloads
                        mime="text/csv"
                                    )
            #st.dataframe(big_data)
            for n, i in enumerate(temps):
                # color_list = [main_color, ref_color]
                fill_type = ["tonexty", None] if not show_full_dif else ['tonexty']
                text = ["", f'{int(i)} °C'] if not show_full_dif else [f'{i} ºC']
                width = [2, 1.5]
                x_max = st.session_state["regs_" + str(i)][1]
                x_min = st.session_state["regs_" + str(i)][0]
                baseline = n*(dif + margin) if reverse_temp else -n*(dif + margin)
                if not show_full_dif:    
                    for j in [1, 0]:
                        line_c = color_dict[i] if j==0 else ref_color
                        fig.add_trace(
                            go.Scatter(
                                x = big_data[i][j][eje_x],
                                y=big_data[i][j]["Heat Flow"],
                                #line_color=color_list[j],
                                # fill=fill_type[j],
                                # fillcolor=shade_color,
                                line = dict(color=line_c, width = width[j])
                            )
                        )
                        if label_temps:
                            fig.add_annotation(
                                x=big_data[i][j][eje_x].iloc[-1]
                                * 1.1,  # x position of the last point
                                y = baseline + big_data[temps[0]][0]["Heat Flow"].iloc[-1],  # y position of the last point
                                text=text[j],  # The text you want to display
                                showarrow=False,  # Optionally show an arrow pointing to the last point
                                arrowhead=2,  # Customize the arrowhead
                                ax=20,
                                ay=-20,  # Adjust the position of the annotation
                                font=dict(
                                    size=18, color=color_dict[i], family = 'Arial'
                                ),  # Customize the appearance of the text
                            )
                    for j in [1, 0]:
                        line_c = color_dict[i] if j==0 else ref_color
                        integration_mask = (big_data[int(i)][j][eje_x] >= x_min) & (big_data[int(i)][j][eje_x] <= x_max)
                        fig.add_trace(
                            go.Scatter(
                                x = big_data[i][j][eje_x][integration_mask],
                                y=big_data[i][j]["Heat Flow"][integration_mask],
                                #line_color=color_list[j],
                                fill=fill_type[j],
                                fillcolor=hex_to_rgba(line_c),
                                line = dict(color=line_c, width = width[j])
                            )
                        )
                else:
                    
                    line_c = color_dict[i]
                    fig.add_trace(
                        go.Scatter(
                            x = dif_df[f'{eje_x}_{i}'],
                            y=dif_df[f'dif_{i}'],
                            #line_color=color_list[j],
                            # fill=fill_type[j],
                            # fillcolor=shade_color,
                            line = dict(color=line_c, width = width[0])
                        )
                    )
                    if label_temps:
                        fig.add_annotation(
                            x=dif_df[f'{eje_x}_{i}'].iloc[-1]
                            * 1.1,  # x position of the last point
                            y=baseline,  # y position of the last point
                            text=text[0],  # The text you want to display
                            showarrow=False,  # Optionally show an arrow pointing to the last point
                            arrowhead=2,  # Customize the arrowhead
                            ax=20,
                            ay=-20,  # Adjust the position of the annotation
                            font=dict(
                                size=18, color=line_c, family = 'Arial'
                            ),  # Customize the appearance of the text
                        )

                    line_c = color_dict[i]
                    integration_mask = (dif_df[f'{eje_x}_{i}'] >= x_min) & (dif_df[f'{eje_x}_{i}'] <= x_max)
                    

                    fig.add_trace(
                        go.Scatter(
                            x = dif_df[f'{eje_x}_{i}'][integration_mask],
                            y=[baseline]*len(dif_df[f'{eje_x}_{i}'][integration_mask]),
                            #line_color=color_list[j],
                            # fill=fill_type[0],
                            fillcolor=hex_to_rgba(line_c),
                            line = dict(color=line_c, width = 0)
                        )
                    )
                    fig.add_trace(
                        go.Scatter(
                            x = dif_df[f'{eje_x}_{i}'][integration_mask],
                            y=dif_df[f'dif_{i}'][integration_mask],
                            #line_color=color_list[j],
                            fill=fill_type[0],
                            fillcolor=hex_to_rgba(line_c),
                            line = dict(color=line_c, width = width[0])
                        )
                    )

                #   Plot the labels on each curve
                fig.update_traces(textposition="middle right")
                fig.update_xaxes(

                                showline=True,
                                linecolor = 'black',
                                # mirror = 'all',
                                ticks='inside',
                                tickcolor='black',
                                minor=dict(ticklen=2, ticks='inside'))
                
                if toggle_grid:
                    fig.update_xaxes(
                        showgrid=True,
                        gridcolor="#C7C7C7",
                        griddash='dash',
                        minor_griddash='dash',
                    )

        if mode != "FULL":
            #   Plot the labels on each curve
            fig.update_traces(textposition="middle right")
            fig.update_xaxes(
                            showline=True,
                            linecolor = 'black',
                            ticks='inside',
                            tickcolor='black',
                            minor=dict(ticklen=2, ticks='inside'))

            with inte:
                fig2.update_traces(marker=dict(color=list(color_dict.values()), size=13))
                fig2.update_layout(showlegend=False)
                with st.container(horizontal=True, horizontal_alignment="center"):
                    st.plotly_chart(fig2, width='content' ,config={
                        'responsive':False,
                        'toImageButtonOptions': {
                                            'format': 'png', # one of png, svg, jpeg, webp
                                            'filename': f'{chip_name}_enthalpies',
                                            'height': 525,
                                            'width': 520,
                                            'scale': 5 # Multiply title/legend/axis/canvas sizes by this factor
                                        }})
                    
                result_string = "\n".join(
                    f"{row['temps']}\t{row['enthalpies']}"
                    for index, row in intsdf.iterrows()
                )
                ent_filename = f'{chip_name}enthalpies_normalized.csv' if mode == 'NORMALIZE' else f'{chip_name}enthalpies.csv'
                with st.container(horizontal=True, horizontal_alignment="center"):
                    st.download_button(label= "download enthalpies",
                                    data = result_string,
                                    file_name=ent_filename,
                                    mime="text/csv")
        #   Show main graph
        xaxis_range = [big_data[temps[0]][0][eje_x].min(), big_data[temps[0]][0][eje_x].max()] #[np.sign(load_begin) * np.abs(load_begin) * 1.05, load_fin * 1.05]
        # print(dif_df[f'dif_{temps[-1]}'].iloc[0])
        if mode == 'FULL':
            if show_scale:
                sc.add_scalebar(fig, xaxis_range, yaxis_range, scale_factor=scalebar_scale)
        fig1_h = 660
        if eje_x != 't':
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",  # outside the axes
                plot_bgcolor="rgba(0,0,0,0)",    # inside the axes
                autosize=False,
                showlegend=False,
                height=fig1_h,
                margin=dict(l=5, r=5, t=5, b=5),
                width = 400,
                yaxis=dict(visible=False, showline=False, mirror ='all'),
                xaxis_title='Temperature / °C',
                xaxis=dict(visible = True,
                    title=dict(
                        font=dict(size=20, color="black", family='Arial')
                    ),
                    tickfont=dict(size=18, color="black")
                ),
            )
        else:
                    fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",  # outside the axes
                plot_bgcolor="rgba(0,0,0,0)",    # inside the axes
                autosize=False,
                showlegend=False,
                height=fig1_h,
                width = 400,
                margin=dict(l=5, r=5, t=5, b=5),
                yaxis=dict(visible=False, showline=True, mirror ='all'),
                xaxis=dict(visible = True,
                    title=dict(
                        font=dict(size=20, color="black", family='Arial')
                    ),
                    tickfont=dict(size=18, color="black")
                ),
                xaxis_title='Time / s',
            )
        with graf:
            figname = f'{chip_name}full_data' if mode =='FULL' else f'{chip_name}{Ta}_data'
            # _, cent, _ = st.columns ([1, 1, 1])
            with st.container(horizontal=True, horizontal_alignment="center"):
                st.plotly_chart(fig, width = 'content', config={
                    'responsive':False,
                    'toImageButtonOptions': {
                        'format': 'png', # one of png, svg, jpeg, webp
                        'filename': figname,
                        'height': 750,
                        'width': 450,
                        'scale': 5 # Multiply title/legend/axis/canvas sizes by this factor
                    }})#width = 'container', **{"config": config})
    except IndexError as e:
        with st.container(horizontal=True, horizontal_alignment="center"):
            st.write('IndexError: Likely bad Data :.(')
    except KeyboardInterrupt as e:
        pass
        # with inte:
        # st.write('Please Input data and confirm temperature ranges')
    except UnboundLocalError as e:
            # st.write('UnboundLocal', e)
            pass
    
    except Exception as e:
        st.write(e)
        pass

    #except TypeError:
    #    with graf:
    #        st.markdown('<p class="big-font">Missing File:</p>', unsafe_allow_html=True)
    #        for key, (df1, df2) in big_data.items():
    #            if df1 is None:
    #                st.write("Ta = ", key)
    #            if df2 is None:
    #                st.write("Ta = ", key, "_ref")
    #except KeyError:
    #    with graf:
    #        st.markdown('<p class="big-font">Upload Files</p>', unsafe_allow_html=True)
