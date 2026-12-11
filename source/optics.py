# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Pinned native actual HMC scene witness renderer."""
from pathlib import Path
import sys
import author as a

def render(hmc,entry,dest):
    rows=a.header()
    rows.append(a.N.invoke('optical','radiance.render_gpu_hybrid','{source:"body-scene",entry:"'+entry+
       '",resolution:[768,1024],camera:{yaw_rad:0.12,pitch_rad:0.08,zoom:2.3,target:[0.0,0.82,0.0]},clear_linear_rgba:[0.033,0.051,0.081,1],"quality_profile":"preview"}'.replace('"quality_profile"','quality_profile')))
    rows.append(a.N.invoke('photo','radiance.encode_rgba_png','{image:optical.radiance}'))
    a.N.execute_vibe(dest,a.N.source(rows,{'registered-organ-view.png':'photo'}),'render.hmc',[('body-scene','hmc',hmc)])
if __name__=='__main__':
    render(Path(sys.argv[1]),sys.argv[2],a.RUN/'native-scene-optic')
