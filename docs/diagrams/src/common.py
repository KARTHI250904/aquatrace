HDR = '''graph [fontname="Helvetica", fontsize=12, bgcolor="white", pad=0.3, nodesep=0.35, ranksep=0.55];
node [fontname="Helvetica", fontsize=11, shape=box, style="rounded,filled", fillcolor="#FFFFFF", color="#555555", margin="0.18,0.1"];
edge [fontname="Helvetica", fontsize=10, color="#555555", fontcolor="#333333", arrowsize=0.8];
'''
ACC = '#DCE8FA'
def store(id_, text, w=None):
    return f'{id_} [shape=plaintext, style="", label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="8"><TR><TD SIDES="TB" BGCOLOR="{ACC}">{text}</TD></TR></TABLE>>];'
def entity(id_, text):
    return f'{id_} [shape=box, style="filled", fillcolor="#F3F3F3", label="{text}"];'
def proc(id_, num, text):
    return f'{id_} [shape=box, style="rounded,filled", fillcolor="#FFFFFF", penwidth=1.3, label=<<B>{num}</B><BR/>{text}>];'
