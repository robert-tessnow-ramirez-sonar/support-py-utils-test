

def ppdict(obj:dict):
    """pretty print a dictionary"""
    largest = max([len(k) for k,v in obj.items()])
    for k,v in obj.items():
        print(f'{k} {" " * (largest - len(k))} {v}')

def pplist(tdl:list):
    """pretty print a 2d list filled with 2 element lists"""
    largest = max([len(l[0]) for l in tdl])
    for l in tdl:
        space = " " * (largest - len(l[0]))
        space += " "
        print(space.join(l))