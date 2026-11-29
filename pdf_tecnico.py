from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
from io import BytesIO
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

def gerar_pdf(arquivo, parametros, dados, v1, v2, imagem=None, fabricacao=None):
    estilos = getSampleStyleSheet()
    elementos = [Paragraph('Ortho3D | Relatório técnico', estilos['Title']), Paragraph('Protótipo acadêmico experimental — sem validação mecânica ou clínica.', estilos['Normal']), Spacer(1,12)]
    def secao(titulo, pares):
        elementos.append(Paragraph(escape(titulo), estilos['Heading2']))
        linhas = [['Propriedade','Valor']]
        for k,v in pares:
            if isinstance(v,bool): v = 'Sim' if v else 'Não'
            elif isinstance(v,float): v = f'{v:.4f}'
            linhas.append([Paragraph(escape(str(k)),estilos['BodyText']),Paragraph(escape(str(v)),estilos['BodyText'])])
        t=Table(linhas,colWidths=[245,235],repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#19868c')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#edf4f4')]),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        elementos.extend([t,Spacer(1,10)])
    if imagem:
        img=Image(imagem); escala=min(460/img.imageWidth,240/img.imageHeight); img.drawWidth=img.imageWidth*escala; img.drawHeight=img.imageHeight*escala; elementos.append(img)
    secao('Parâmetros do modelo (mm, salvo indicação)',parametros.items())
    secao('Resultados geométricos',[(k,dados[k]) for k in ['vertices','faces','volume_solido','volume','economia','massa_vazada','massa_solida','area_vazada']])
    fig=Figure(figsize=(6,2.6)); FigureCanvasAgg(fig); ax=fig.add_subplot(111); ax.bar(['Sólida','Voronoi'],[dados['volume_solido'],dados['volume']],color=['#89949e','#19868c']); ax.set_ylabel('Volume (cm³)'); fig.tight_layout(); buf=BytesIO(); fig.savefig(buf,format='png',dpi=150); buf.seek(0); elementos.append(Image(buf,width=450,height=195))
    for i,v in enumerate((v1,v2),1): secao(f'Validação — metade {i}',v.items())
    if fabricacao:
        for i,r in enumerate(fabricacao['relatorios'],1):
            secao(f'Fabricação — metade {i}',list(r['validacao'].items())+list(r['melhor_orientacao'].items())+list(r['filamento'].items()))
    elementos.append(Paragraph('Limitações: economia baseada em volume geométrico; estimativas sem suportes ou perdas. As verificações não comprovam resistência mecânica, segurança clínica ou sucesso da impressão. Autointerseções somente verificadas quando consta análise de fabricação completa.',estilos['Normal']))
    SimpleDocTemplate(str(arquivo),pagesize=A4,rightMargin=50,leftMargin=50).build(elementos)
