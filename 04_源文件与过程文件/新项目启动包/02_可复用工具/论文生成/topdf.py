import win32com.client, os, sys
w = win32com.client.DispatchEx("Word.Application"); w.Visible=False; w.DisplayAlerts=0
for f in sys.argv[1:]:
    doc = w.Documents.Open(os.path.abspath(f), ReadOnly=True)
    doc.ExportAsFixedFormat(os.path.abspath(f)+".pdf", 17)
    doc.Close(False)
w.Quit()
