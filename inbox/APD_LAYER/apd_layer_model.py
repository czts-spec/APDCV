#!/usr/bin/env python3
"""
Послойная модель APD (reach-through, обратное смещение) -> что 1 МГц "видит" на каждом V.

ВСЕ ПАРАМЕТРЫ В CONFIG — УСЛОВНЫЕ (иллюстративный reach-through Si APD), замените своими.
Модель: 1D, приближение полного обеднения, n+ сторона пренебрежимо тонкая;
        обеднённая область = ёмкость C_dep; необеднённый стек слоёв = последовательные RC (σ=qμN).
Выход: C_dep(V) [= квазистатика без медленных ловушек], C_p(V,f), G_p/ω, ωτ_eff(V),
       профили N(x) из C_dep и из C_p(1 МГц), PNG + CSV.
"""
import numpy as np, csv, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ------------------------------ CONFIG (условные значения) ------------------------------
CONFIG = dict(
    layers=[  # от p-n перехода вглубь: name, N [см^-3], d [см], μ_дырок [см²/(В·с)]
        dict(name="p (заряд/умножение)", N=4e15, d=5e-4,  mu=400),
        dict(name="π (поглощение)",      N=1e13, d=30e-4, mu=450),
        dict(name="p+ (подложка)",       N=1e19, d=10e-4, mu=60),
    ],
    area_cm2=(100e-4)**2,     # 100x100 мкм (из λ/L в All_bridges.md)
    eps_r=11.7, Vbi=0.9,      # В
    V=np.linspace(0.5, 120, 400),   # обратное смещение, В (пробой не моделируется)
    f_meas=1e6,               # частота измерения, Гц
    f_grid=np.logspace(3, 9, 61),
)
q=1.602176634e-19; eps0=8.8541878e-14  # Ф/см

def build(cfg):
    dx=5e-7  # 5 нм
    xs=[];Ns=[];mus=[];idx=[];x0=0.0
    for i,L in enumerate(cfg["layers"]):
        n=int(round(L["d"]/dx)); x=x0+(np.arange(n)+0.5)*dx
        xs.append(x);Ns.append(np.full(n,L["N"]));mus.append(np.full(n,L["mu"]));idx.append(np.full(n,i));x0+=L["d"]
    return np.concatenate(xs),np.concatenate(Ns),np.concatenate(mus),np.concatenate(idx),dx

def model(cfg):
    A=cfg["area_cm2"]; eps=cfg["eps_r"]*eps0
    x,N,mu,li,dx=build(cfg)
    Vw=np.cumsum(q*x*N*dx)/eps                     # V(w) = q/ε ∫ x N dx  (полное обеднение до w)
    Lt=sum(L["d"] for L in cfg["layers"])
    V=cfg["V"]; w=np.interp(V+cfg["Vbi"],Vw,x)     # глубина обеднения
    w=np.minimum(w,Lt)
    Cdep=eps*A/w
    # необеднённый стек: у каждого слоя остаток t_i = max(0, d_i - max(0, w - x_start_i))
    starts=np.cumsum([0]+[L["d"] for L in cfg["layers"]])[:-1]
    rho=[1/(q*L["mu"]*L["N"]) for L in cfg["layers"]]
    def stack_Z(wv,om):
        Z=0j; Rdc=0.0
        for L,s,r in zip(cfg["layers"],starts,rho):
            t=L["d"]-min(max(wv-s,0.0),L["d"])
            if t<=1e-9: continue
            Gi=A/(r*t); Ci=eps*A/t; Z+=1/(Gi+1j*om*Ci); Rdc+=r*t/A
        return Z,Rdc
    om_m=2*np.pi*cfg["f_meas"]
    Cp_m=np.empty_like(V);Gpw_m=np.empty_like(V);wtau=np.empty_like(V)
    for k,(wv,Cd) in enumerate(zip(w,Cdep)):
        Zn,Rdc=stack_Z(wv,om_m); Y=1/(Zn+1/(1j*om_m*Cd))
        Cp_m[k]=Y.imag/om_m; Gpw_m[k]=Y.real/om_m; wtau[k]=om_m*Rdc*Cd
    Fg=cfg["f_grid"]; Cp_f=np.empty((len(V),len(Fg)))
    for k,(wv,Cd) in enumerate(zip(w,Cdep)):
        for j,f in enumerate(Fg):
            om=2*np.pi*f; Zn,_=stack_Z(wv,om); Cp_f[k,j]=(1/(Zn+1/(1j*om*Cd))).imag/om
    return dict(V=V,w=w,Cdep=Cdep,Cp=Cp_m,Gpw=Gpw_m,wtau=wtau,Cp_f=Cp_f,Fg=Fg,x=x,N=N,A=A,eps=eps)

def profile(C,V,A,eps):
    """N(x) = 2/(q ε A² d(1/C²)/dV), x = εA/C"""
    d=np.gradient(1/C**2,V); xx=eps*A/C
    with np.errstate(divide="ignore",invalid="ignore"): Na=2/(q*eps*A**2*d)
    return xx,Na

if __name__=="__main__":
    out=os.path.dirname(os.path.abspath(__file__)); r=model(CONFIG); V=r["V"]
    delta=100*(1-r["Cp"]/r["Cdep"])
    print("Слои:"); [print(f"  {L['name']:22s} N={L['N']:.1e} d={L['d']*1e4:5.1f} мкм μ={L['mu']} ρ={1/(q*L['mu']*L['N']):.3g} Ом·см") for L in CONFIG["layers"]]
    print(f"A={r['A']:.2e} см², f_meas={CONFIG['f_meas']:.0e} Гц\n")
    print(f"{'V,В':>7s}{'w,мкм':>8s}{'C_dep,пФ':>10s}{'C_p(1МГц),пФ':>14s}{'δ,%':>8s}{'ωτ_eff':>9s}{'G_p/ω,пФ':>10s}  оценка")
    for v in (1,2,5,10,20,40,60,80,100,120):
        k=int(np.argmin(abs(V-v)))
        verdict="ok" if delta[k]<1 else ("граница" if delta[k]<5 else "НЕ HF")
        print(f"{V[k]:7.1f}{r['w'][k]*1e4:8.2f}{r['Cdep'][k]*1e12:10.3f}{r['Cp'][k]*1e12:14.3f}{delta[k]:8.2f}{r['wtau'][k]:9.3f}{r['Gpw'][k]*1e12:10.3f}  {verdict}")
    bad=V[delta>=5]; mid=V[(delta>=1)&(delta<5)]
    print(f"\nδ>=5%: V∈[{bad.min():.1f},{bad.max():.1f}] В" if bad.size else "\nδ>=5%: нет")
    print(f"1%<=δ<5%: V∈[{mid.min():.1f},{mid.max():.1f}] В" if mid.size else "1%<=δ<5%: нет")
    # CSV
    with open(os.path.join(out,"apd_layer_model.csv"),"w",newline="",encoding="utf-8") as fh:
        wr=csv.writer(fh); wr.writerow(["V_V","w_um","C_dep_F","C_p_1MHz_F","G_p_over_omega_F","delta_pct","omega_tau_eff"])
        for i in range(len(V)): wr.writerow([V[i],r["w"][i]*1e4,r["Cdep"][i],r["Cp"][i],r["Gpw"][i],delta[i],r["wtau"][i]])
    # Рисунок
    fig=plt.figure(figsize=(14,10))
    ax=fig.add_subplot(2,2,1); ax.plot(V,r["Cdep"]*1e12,label="C_dep (квазистатика, без медл. ловушек)"); ax.plot(V,r["Cp"]*1e12,"--",label="C_p при 1 МГц (модель)")
    ax.set_xlabel("V_reverse, В"); ax.set_ylabel("C, пФ"); ax.set_yscale("log"); ax.legend(); ax.grid(alpha=.3); ax.set_title("Две ёмкости на общей оси V — разные величины")
    ax=fig.add_subplot(2,2,2); ax.plot(V,delta); ax.axhline(1,ls=":",c="g"); ax.axhline(5,ls=":",c="r")
    ax.set_xlabel("V_reverse, В"); ax.set_ylabel("δ = 1 − C_p/C_dep, %"); ax.grid(alpha=.3); ax.set_title("Карта пригодности 1 МГц по смещению (серия R_нейтр·C_обедн)")
    ax2=ax.twinx(); ax2.plot(V,r["wtau"],c="C3",alpha=.6); ax2.set_ylabel("ωτ_eff",color="C3")
    ax=fig.add_subplot(2,2,3); x_true=r["x"]*1e4
    ax.step(x_true,r["N"],where="mid",c="k",lw=1,label="истинный N(x)")
    for C,lab,st in ((r["Cdep"],"из C_dep","-"),(r["Cp"],"из C_p(1 МГц)","--")):
        xx,Na=profile(C,V,r["A"],r["eps"]); m=(Na>0)&np.isfinite(Na); ax.plot(xx[m]*1e4,Na[m],st,label=f"N_app {lab}")
    ax.set_yscale("log"); ax.set_xlabel("x, мкм"); ax.set_ylabel("N, см⁻³"); ax.set_ylim(1e12,1e17); ax.legend(); ax.grid(alpha=.3); ax.set_title("Профиль легирования: влияние 1 МГц на восстановление")
    ax=fig.add_subplot(2,2,4,projection="3d"); Vm=V[::8]; Fm=np.log10(r["Fg"]); Z=r["Cp_f"][::8]*1e12
    X,Y=np.meshgrid(Vm,Fm,indexing="ij"); ax.plot_surface(X,Y,np.log10(Z),cmap="viridis",linewidth=0,antialiased=True,alpha=.9)
    j=int(np.argmin(abs(Fm-np.log10(CONFIG["f_meas"])))); ax.plot(Vm,np.full_like(Vm,Fm[j]),np.log10(Z[:,j]),"r",lw=3,label="срез 1 МГц")
    ax.set_xlabel("V, В"); ax.set_ylabel("lg f, Гц"); ax.set_zlabel("lg C_p, пФ"); ax.set_title("Модельная поверхность C_p(V,f); красная = срез 1 МГц"); ax.legend()
    fig.tight_layout(); fig.savefig(os.path.join(out,"apd_layer_model.png"),dpi=120); print("\nsaved: apd_layer_model.png, apd_layer_model.csv")
