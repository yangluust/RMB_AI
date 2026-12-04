"""Shared categorical-effect standardization; specification is in ../docs/build_forecast_disagreement.md."""
from __future__ import annotations
import numpy as np
import pandas as pd


def standardize(*, cells: pd.DataFrame, outcome: str, display: str, controls: list[str], tolerance: float):
    if display in controls or len(set(controls))!=len(controls):raise ValueError('Display and controls must be distinct')
    factors=controls+[display]
    if cells[[outcome]+factors].isna().any().any():raise ValueError('Missing model field')
    y=cells[outcome].to_numpy(dtype=float)
    if not np.isfinite(y).all():raise ValueError('Nonfinite dependent variable')
    levels={key:sorted(cells[key].unique()) for key in factors}
    columns=[np.ones((len(cells),1))];terms=[{'term':'Intercept','factor':'Intercept','level':''}];slices={}
    for key in factors:
        codes=pd.Categorical(cells[key],categories=levels[key]).codes
        dummy=np.eye(len(levels[key]))[codes,1:];start=sum(part.shape[1] for part in columns)
        slices[key]=slice(start,start+dummy.shape[1]);columns.append(dummy)
        terms.extend({'term':f'{key}[{level}]','factor':key,'level':str(level)} for level in levels[key][1:])
    x=np.column_stack(columns)
    beta,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=x.shape[1]:raise ValueError('FE design is rank deficient; effects are not separately identified')
    reference=np.linalg.solve(x.T@x,x.T@y)
    fit=x@beta;residual=y-fit
    reference_error=float(np.max(np.abs(fit-x@reference)))
    orthogonality=float(np.max(np.abs(x.T@residual))/len(cells))
    if reference_error>tolerance or orthogonality>tolerance:raise ValueError('Independent normal-equation or residual check failed')
    pooled=x.mean(axis=0);nodes=[];grid=[]
    for level in levels[display]:
        counterfactual=pooled.copy();counterfactual[slices[display]]=0;index=levels[display].index(level)
        if index:counterfactual[slices[display].start+index-1]=1
        nodes.append({display:level,'forecast_disagreement_fe_bp':float(counterfactual@beta)})
    for key in controls:
        frequencies=cells[key].value_counts().reindex(levels[key])
        grid.extend({'factor':key,'level':str(level),'cells':int(count),'pooled_weight':float(count/len(cells))} for level,count in frequencies.items())
    coefficients=pd.DataFrame(terms);coefficients['coefficient_bp']=beta
    fitted=cells[['date','target_id',outcome]].copy() if {'date','target_id'}.issubset(cells) else pd.DataFrame({outcome:y})
    fitted['fitted_disagreement_bp']=fit;fitted['residual_disagreement_bp']=residual
    adjusted=pd.DataFrame(nodes)
    diagnostics={'dependent':outcome,'scale':'raw cell sample SD ×10,000; linear adjustment on bp scale',
      'display':display,'controls':controls,'weights':'one per date × target cell','cells':len(cells),
      'design_columns':x.shape[1],'design_rank':int(rank),'reference_categories':{key:str(value[0]) for key,value in levels.items()},
      'standardization':'common pooled distribution of control categories, equal cell weights',
      'independent_normal_equation_max_fitted_difference_bp':reference_error,'mean_residual_orthogonality_max_bp':orthogonality,
      'negative_adjusted_nodes':adjusted.loc[adjusted.forecast_disagreement_fe_bp.lt(0),display].astype(str).tolist(),
      'inference':'descriptive point estimates; no standard errors or significance claims',
      'post_adjustment_transformation':'none; no square root, clipping, absolute value or institution demeaning'}
    return adjusted,coefficients,fitted,pd.DataFrame(grid),diagnostics
