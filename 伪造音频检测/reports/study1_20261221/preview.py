import pypdfium2 as pdf
from PIL import Image
d=pdf.PdfDocument("RawNet2_report.pdf")
print(len(d))
im=Image.new("RGB",(5*210,275*((len(d)+4)//5)),"#cccccc")
for i,page in enumerate(d):
    img=page.render(scale=.34).to_pil()
    im.paste(img,(i%5*210,i//5*275))
im.save("pages.png")
