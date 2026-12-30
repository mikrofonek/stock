"""Exports for the same selected items and locations displayed by stock_view."""
from io import BytesIO
from decimal import Decimal


def export(path, selection, items, places, stores, units, label, amount, fmt, money):
    day=selection['day']
    filename='stav-skladu-'+day
    criteria=[(title,selection[key]) for key,title in [('day','Datum'),('q','Díl'),('category','Kategorie'),('warehouse','Sklad'),('rack','Regál'),('shelf','Police')] if selection[key]]
    totals=' · '.join(fmt(q)+' '+unit for unit,q in sorted(units.items()))
    if path.endswith('.pdf'):
        from reports import build
        notes=[' · '.join(title+' '+value for title,value in criteria),
               f'Počet druhů: {len(items)} · Množství: {totals}',label+': '+amount,
               'Částky FIFO jsou za celý sklad, množství podle vybraného umístění.']
        rows=[('Celkem',code,name,'',str(q).replace('.',',')+' '+unit) for code,name,q,unit in items]
        rows.extend(('Umístění',code,name,' / '.join((w,r,s)),str(q).replace('.',',')+' '+unit)
                    for code,name,w,r,s,q,unit in places)
        rows.extend(('Hodnota',code,name,w,money(int(v*1000000))) for code,name,w,v in stores)
        pdf=build('Stav skladu k '+day,['Rozpis','Číslo dílu','Materiál','Sklad / místo','Množství nebo Kč'],rows,notes,[58,95,142,114,96])
        return pdf,filename+'.pdf','application/pdf'
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    book=Workbook()
    book.remove(book.active)
    def sheet(title,headers,rows,widths):
        ws=book.create_sheet(title)
        ws.freeze_panes='A2'
        for i,width in enumerate(widths,1):
            ws.column_dimensions[get_column_letter(i)].width=width
        for n,row in enumerate([headers,*rows],1):
            for col,value in enumerate(row,1):
                cell=ws.cell(n,col,value)
                if isinstance(value,str): cell.data_type='s'
                if isinstance(value,Decimal): cell.number_format='#,##0.00####' if title=='Hodnota skladu' else '#,##0.###'
                if n==1:
                    cell.font=Font(bold=True,color='FFFFFF')
                    cell.fill=PatternFill('solid',fgColor='183953')
        if title!='Výběr': ws.auto_filter.ref=ws.dimensions
    sheet('Výběr',['Filtr a součty','Výsledek'],criteria+[('Počet druhů',len(items)),('Množství',totals),(label,amount)],[62,52])
    sheet('Podle dílu',['Číslo dílu','Materiál','Množství','MJ'],items,[24,50,18,12])
    sheet('Umístění',['Číslo dílu','Materiál','Sklad','Regál','Police','Množství','MJ'],places,[24,50,26,18,18,18,12])
    sheet('Hodnota skladu',['Číslo dílu','Materiál','Celý sklad','Kč bez DPH'],stores,[24,50,26,24])
    out=BytesIO()
    book.save(out)
    return out.getvalue(),filename+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
