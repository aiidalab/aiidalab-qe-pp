def resized_cube_files(folder: str = "parent_folder"):
    """Return qualitative previews sampled on the original CUBE grid.

    Aim for two samples per angstrom, as in the CP2K cube previews. A stride
    must divide its axis size so that the retained samples keep their physical
    coordinates when the viewer spans the unchanged cell. No interpolation or
    normalization is applied. These previews are not for quantitative analysis;
    disable cube reduction to retain the full grid in AiiDA.
    """
    import os
    import re

    import numpy as np
    from pymatgen.io.common import VolumetricData

    results = {}
    for filename in os.listdir(folder):
        if filename.endswith(".fileout"):
            filepath = os.path.join(folder, filename)
            volumetric_data = VolumetricData.from_cube(filepath)
            data = volumetric_data.data["total"]
            spacing = np.linalg.norm(
                volumetric_data.structure.lattice.matrix, axis=1
            ) / np.array(data.shape)
            targets = np.round(1.0 / (2.0 * spacing)).astype(int)
            strides = [
                max(
                    step
                    for step in range(1, min(max(int(target), 1), size) + 1)
                    if size % step == 0
                )
                for size, target in zip(data.shape, targets)
            ]
            resized_data = data[:: strides[0], :: strides[1], :: strides[2]].tolist()
            print(
                f"CUBE preview {filename}: {data.shape} -> {np.shape(resized_data)}, strides {strides}",
                flush=True,
            )

            if "aiida.fileout" == filename:
                results["aiida_fileout"] = resized_data
            else:
                filename_prefix = "aiida.filplot"
                filename_suffix = "aiida.fileout"
                pattern = (
                    rf"{re.escape(filename_prefix)}_?(.*?){re.escape(filename_suffix)}"
                )
                matches = re.search(pattern, filename)
                label = matches.group(1).rstrip("_")
                results[label] = resized_data

    return results


def get_jupyter_base_url():
    from notebook import notebookapp

    """Detects whether the Jupyter server is running in a multi-user setup and returns the appropriate base URL."""
    try:
        servers = list(notebookapp.list_running_servers())
        if servers:
            base_url = servers[0].get("base_url", "/")
            return base_url.rstrip("/")
    except Exception as e:
        print(f"Error detecting Jupyter server base URL: {e}")
    return ""


def download_remote_file(remote_folder, temp_file_name, file_download):
    import os
    import threading
    import time
    from IPython.display import display, Javascript

    jupyter_dir = "/home/jovyan"
    os.makedirs(jupyter_dir, exist_ok=True)

    temp_file_path = os.path.join(jupyter_dir, temp_file_name)

    try:
        remote_folder.getfile(file_download, temp_file_path)

        # Ensure file exists and is not empty
        if not os.path.exists(temp_file_path) or os.path.getsize(temp_file_path) == 0:
            print("ERROR: Downloaded file is empty.")
            return

        base_url = get_jupyter_base_url()
        jupyter_path = f"{base_url}/files/{temp_file_name}"

        js_download = Javascript(
            f"""
            var link = document.createElement('a');
            link.href = "{jupyter_path}";
            link.download = "{temp_file_name}";
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            setTimeout(function() {{
                fetch("{jupyter_path}", {{ method: 'HEAD' }})
                .then(response => {{
                    if (response.status === 404) {{
                        console.log("File already deleted.");
                    }} else {{
                        fetch('/delete_file', {{
                            method: 'POST',
                            headers: {{ 'Content-Type': 'application/json' }},
                            body: JSON.stringify({{'file_path': '{temp_file_path}'}})
                        }})
                        .then(response => console.log("File deletion request sent."));
                    }}
                }});
            }}, 90000);
            """
        )
        display(js_download)

        def delete_file():
            time.sleep(120)
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

        threading.Thread(target=delete_file, daemon=True).start()

    except Exception as e:
        print(f"Error: {e}")
