import numpy as np
import pandas as pd
from pathlib import Path
import importlib.util
p=Path(__file__).parents[1]/'analyze_step1.py'; s=importlib.util.spec_from_file_location('step1',p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)

def main():
 level=pd.Series([1.,1.,1.1,0.9]); prior=pd.Series([1.,1.,1.,1.]); out=m.classify(level=level,prior=prior,bp_scale=10000.)
 assert out.revision_event_audited.tolist()==[0,0,1,1]
 assert np.allclose(out.revision_level_audited,[0.,0.,.1,-.1])
 assert np.isclose(out.revision_bp_audited.iloc[2],10000*np.log(1.1))
 frame=pd.DataFrame({'e':[0,1,1],'b':[np.nan,100.,-50.],'l':[np.nan,.1,-.1]})
 r=m.summarize(frame,'e','b','l',[.9,.95]); assert (r['zero_or_nonrevision'],r['positive_revision'],r['negative_revision'])==(1,1,1)
 print('step1 unit tests passed')
if __name__=='__main__': main()
