import matplotlib as mpl, matplotlib.pyplot as plt
C=dict(blue="#257de0",orange="#f47230",aqua="#00b894",yellow="#f2a600",magenta="#ee7fac",green="#008a17",violet="#6a4ce2",red="#ec4647"); INK="#191919"; SUB="#666666"; GRID="#e6e6e6"; GREY="#b5b5b5"
mpl.rcParams.update({"font.family":"DejaVu Sans","font.size":8.5,"axes.edgecolor":"#bdbdbd","axes.linewidth":.7,"axes.labelcolor":SUB,"text.color":INK,"xtick.color":SUB,"ytick.color":SUB,"axes.spines.top":False,"axes.spines.right":False,"axes.titlesize":9.5,"axes.titleweight":"bold","axes.titlelocation":"left","axes.grid":False,"grid.color":GRID,"grid.linewidth":.6,"legend.frameon":False,"figure.dpi":110,"savefig.dpi":300,"savefig.bbox":"tight","pdf.fonttype":42})
SEQ=mpl.colors.LinearSegmentedColormap.from_list("seq",["#f4f8fd","#a9cdf5","#257de0","#0d3b73"])
def save(f,n):
    f.savefig(f"figures/{n}.pdf"); f.savefig(f"figures/{n}.png",dpi=300); plt.close(f)
