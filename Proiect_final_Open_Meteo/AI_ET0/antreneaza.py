"""Antrenare ML pentru ET0 de mâine; split temporal fără scurgere de informație."""
import csv
from datetime import date,timedelta
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error,mean_squared_error
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from edge_ai import DOSAR, FEATURES, ET0, citeste_zile, caracteristici, prezice

def dataset(cale):
    zile=citeste_zile(cale)
    X=[]; y=[]; targets=[]; baseline=[]
    for i in range(6,len(zile)-1):
        # Caracteristicile se opresc la D; ținta este D+1.
        X.append(caracteristici(zile[:i+1]))
        y.append(zile[i+1][ET0])
        targets.append(zile[i+1]["data"])
        baseline.append(zile[i][ET0])
    return np.array(X),np.array(y),np.array(targets),np.array(baseline)

def pred(model,X):
    return np.maximum(0,model.predict(X))

def score(y,p):
    return {"mae":float(mean_absolute_error(y,p)),
            "rmse":float(np.sqrt(mean_squared_error(y,p)))}

def export_model(m,nume):
    result={"nume":nume,"features":FEATURES,"target":"ET0 zilnic de mâine (mm/zi)",
            "train_end":"2025-12-31","test_start":"2026-01-01","test_end":"2026-07-31"}
    if isinstance(m,RandomForestRegressor):
        result["tip"]="random_forest"
        result["arbori"]=[{"left":t.tree_.children_left.tolist(),"right":t.tree_.children_right.tolist(),
                          "feature":t.tree_.feature.tolist(),"threshold":t.tree_.threshold.tolist(),
                          "value":t.tree_.value.reshape(-1).tolist()} for t in m.estimators_]
    else:
        scaler,reg=m.steps[0][1],m.steps[1][1]
        result.update(tip="ridge",mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),
                      coef=reg.coef_.tolist(),intercept=float(reg.intercept_))
    return result

def antreneaza():
    X,y,targets,base=dataset(DOSAR/"meteo_zilnice.json")
    train=targets<date(2025,1,1)
    val=(targets>=date(2025,1,1))&(targets<date(2026,1,1))
    test=targets>=date(2026,1,1)
    print("Train:",train.sum(),"| Validare:",val.sum(),"| Test:",test.sum())
    print("Ținte train:",targets[train][0],targets[train][-1])
    print("Ținte validare:",targets[val][0],targets[val][-1])
    print("Ținte test:",targets[test][0],targets[test][-1])
    candidati={
        "Ridge α=1":lambda:make_pipeline(StandardScaler(),Ridge(alpha=1)),
        "Ridge α=10":lambda:make_pipeline(StandardScaler(),Ridge(alpha=10)),
        "Random Forest adâncime 5":lambda:RandomForestRegressor(n_estimators=100,max_depth=5,min_samples_leaf=6,random_state=42,n_jobs=2),
        "Random Forest adâncime 8":lambda:RandomForestRegressor(n_estimators=100,max_depth=8,min_samples_leaf=6,random_state=42,n_jobs=2),
    }
    rezultate={}
    for n,make in candidati.items():
        m=make();m.fit(X[train],y[train])
        rezultate[n]=score(y[val],pred(m,X[val]))
        print(n,"MAE validare:",round(rezultate[n]["mae"],4))
    castigator=min(rezultate,key=lambda n:rezultate[n]["mae"])
    print("Model selectat pe validare:",castigator)
    # Reantrenăm modelul ales pe train+validare, înainte să evaluăm testul.
    m=candidati[castigator]();m.fit(X[train|val],y[train|val])
    p=pred(m,X[test]); b=base[test]
    score_ai=score(y[test],p);score_base=score(y[test],b)
    model=export_model(m,castigator)
    edge=np.array([prezice(model,xx.tolist()) for xx in X[test]])
    print("Diferența maximă sklearn vs edge Python:",np.max(np.abs(p-edge)))
    assert np.allclose(p,edge,atol=1e-5), "Exportul modelului nu coincide cu sklearn."
    (DOSAR/"model_et0.json").write_text(json.dumps(model,ensure_ascii=False),encoding="utf-8")
    metrics={"model":castigator,"n_train":int(train.sum()),"n_validation":int(val.sum()),"n_test":int(test.sum()),
             "validare":rezultate,"baseline_validare":score(y[val],base[val]),
             "test_ai":score_ai,"test_baseline":score_base,
             "imbunatatire_mae_pct":100*(score_base["mae"]-score_ai["mae"])/score_base["mae"]}
    (DOSAR/"metrici.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding="utf-8")
    with (DOSAR/"predictii_test.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(["data_tinta","et0_real_mm","et0_ai_mm","et0_regula_mm"])
        for t,yy,pp,bb in zip(targets[test],y[test],p,b): w.writerow([t,round(float(yy),4),round(float(pp),4),round(float(bb),4)])
    print("MAE test AI:",round(score_ai["mae"],4),"mm/zi")
    print("MAE test regulă:",round(score_base["mae"],4),"mm/zi")
    print("Îmbunătățire MAE:",round(metrics["imbunatatire_mae_pct"],2),"%")
    fig,ax=plt.subplots(2,1,figsize=(11,6),gridspec_kw={"height_ratios":[3,1]})
    ax[0].plot(targets[test],y[test],label="ET0 reper Open-Meteo",color="black",linewidth=1)
    ax[0].plot(targets[test],p,label="AI",color="#2b8971",linewidth=1)
    ax[0].plot(targets[test],b,label="Regulă",color="#cf8839",alpha=.7,linewidth=.8)
    ax[0].set_ylabel("ET0 (mm/zi)");ax[0].set_title("Predicții pe testul nevăzut (ianuarie–iulie 2026)");ax[0].legend()
    ax[1].bar(["Regulă (azi = mâine)","AI"],[score_base["mae"],score_ai["mae"]],color=["#cf8839","#2b8971"])
    ax[1].set_ylabel("MAE (mm/zi)")
    for i,v in enumerate([score_base["mae"],score_ai["mae"]]):ax[1].text(i,v*.9,f"{v:.3f}",ha="center",color="white",fontweight="bold")
    fig.tight_layout();fig.savefig(DOSAR/"evaluare_ai.png",dpi=150);plt.close(fig)

if __name__=="__main__":
    antreneaza()
