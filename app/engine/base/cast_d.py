def put(im, layer, x=0, y=0):
    im.paste(layer, (round(x), round(y)), layer)
