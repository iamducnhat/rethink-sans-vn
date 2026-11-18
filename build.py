from array import array
from collections import defaultdict
from copy import copy
from functools import lru_cache
from math import radians, tan
from pathlib import Path
from itertools import permutations
import argparse
import unicodedata as ud
from fontTools.misc.roundTools import otRound
from fontTools.pens.basePen import BasePen
from fontTools.misc.bezierTools import curveLineIntersections
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables import otTables
from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup, buildAnchor, buildMarkRecord
from donor import extract_accent_groups

VOWELS = 'aăâeêioôơuưyAĂÂEÊIOÔƠUƯY'
TONES = ('', '\u0300', '\u0301', '\u0309', '\u0303', '\u0323')
DOT, HORN, BREVE, HAT = '\u0323', '\u031b', '\u0306', '\u0302'
DOT_SCALE = 0.88

def lighter_dot(contours):
    cx, cy = midpoint_x(contours), midpoint_y(contours)
    return [
        [(otRound(cx + (x-cx)*DOT_SCALE), otRound(cy + (y-cy)*DOT_SCALE), on)
         for x,y,on in ring]
        for ring in contours
    ]

def glyph_name(char, cmap):
    return cmap.get(ord(char), f'uni{ord(char):04X}')

def midpoint_x(groups):
    xs = [x for contour in groups for x,y,on in contour]
    return (min(xs) + max(xs)) / 2

def midpoint_y(groups):
    ys = [y for contour in groups for x,y,on in contour]
    return (min(ys) + max(ys)) / 2

def simple(contours):
    glyph = Glyph()
    glyph.numberOfContours = len(contours)
    coords, flags, ends = [], [], []
    for contour in contours:
        for x,y,on in contour:
            coords.append((otRound(x), otRound(y)))
            flags.append(int(on))
        ends.append(len(coords)-1)
    glyph.coordinates = GlyphCoordinates(coords)
    glyph.flags = array('B', flags)
    glyph.endPtsOfContours = ends
    glyph.program = Program()
    glyph.program.fromBytecode([])
    return glyph

def component(name,x=0,y=0,flags=0):
    obj = GlyphComponent()
    obj.glyphName, obj.x, obj.y, obj.flags = name, x, y, flags
    return obj

def composite(parts):
    obj = Glyph()
    obj.numberOfContours = -1
    obj.components = parts
    return obj

class HorizontalSlice(BasePen):
    def __init__(self, glyphs, y):
        super().__init__(glyphs)
        self.y, self.hits = y, []
    def _moveTo(self, pt):
        self.start = pt
    def _lineTo(self, pt):
        (x1,y1),(x2,y2) = self._getCurrentPoint(),pt
        if min(y1,y2) <= self.y <= max(y1,y2) and y1 != y2:
            self.hits.append(x1 + (x2-x1)*(self.y-y1)/(y2-y1))
    def _qCurveToOne(self, ctl, end):
        curve = [self._getCurrentPoint(),ctl,end]
        for hit in curveLineIntersections(curve,[(-4096,self.y),(4096,self.y)]):
            self.hits.append(hit.pt[0])
    def _closePath(self):
        self._lineTo(self.start)

def right_at(glyphs, name, y):
    pen = HorizontalSlice(glyphs,y)
    glyphs[name].draw(pen)
    return max(pen.hits)

def extend_kerning(font, inherits):
    # Add both left/right class membership and exceptional glyph-to-glyph pairs.
    others = defaultdict(list)
    for new, old in inherits.items():
        others[old].append(new)
    gid = font.getGlyphID
    for lookup in font['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for s in lookup.SubTable:
            if s.Format == 1:
                indexed = dict(zip(s.Coverage.glyphs,s.PairSet))
                for pair_set in indexed.values():
                    original = list(pair_set.PairValueRecord)
                    for rec in original:
                        for new in others.get(rec.SecondGlyph, ()):
                            dup = copy(rec)
                            dup.SecondGlyph = new
                            pair_set.PairValueRecord.append(dup)
                    pair_set.PairValueRecord.sort(key=lambda r: gid(r.SecondGlyph))
                    pair_set.PairValueCount = len(pair_set.PairValueRecord)
                for new,old in inherits.items():
                    if old in indexed:
                        indexed[new] = indexed[old]
                s.Coverage.glyphs = sorted(indexed,key=gid)
                s.PairSet = [indexed[n] for n in s.Coverage.glyphs]
                s.PairSetCount = len(s.PairSet)
            else:
                covered = set(s.Coverage.glyphs)
                for new,old in inherits.items():
                    if old in covered:
                        covered.add(new)
                    for cd in (s.ClassDef1,s.ClassDef2):
                        if old in cd.classDefs:
                            cd.classDefs[new] = cd.classDefs[old]
                s.Coverage.glyphs = sorted(covered,key=gid)

def mark_add(font, sub, name, x, y):
    records = dict(zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord))
    records[name] = buildMarkRecord(0, buildAnchor(otRound(x),otRound(y)))
    font.getReverseGlyphMap(rebuild=True)
    sub.MarkCoverage.glyphs = sorted(records, key=font.getGlyphID)
    sub.MarkArray.MarkRecord = [records[g] for g in sub.MarkCoverage.glyphs]
    sub.MarkArray.MarkCount = len(records)

def normalize_gsub(font, cmap, characters):
    # Support shapers that present decomposed or partly composed characters to GSUB.
    rules = {}
    for c in characters:
        d = ud.normalize('NFD',c)
        if len(d)<2:
            continue
        sequences=set()
        for marks in permutations(d[1:]):
            form=d[0]+''.join(marks)
            if ud.normalize('NFC',form)!=c:
                continue
            sequences.add(tuple(form))
            for j in range(2,len(form)):
                prefix=ud.normalize('NFC',form[:j])
                if len(prefix)==1:
                    sequences.add((prefix,*form[j:]))
        for seq in sorted(sequences):
            if all(ord(ch) in cmap for ch in seq):
                rules[tuple(cmap[ord(ch)] for ch in seq)] = cmap[ord(c)]
    sub = buildLigatureSubstSubtable(rules)
    gt = font['GSUB'].table
    # Run composition ahead of the original contextual mark reordering.
    for lookup in gt.LookupList.Lookup:
        for table in lookup.SubTable:
            stack=[table]
            while stack:
                obj=stack.pop()
                if isinstance(obj,otTables.SubstLookupRecord):
                    obj.LookupListIndex+=1
                if hasattr(obj,'iterSubTables'):
                    stack.extend(item.value for item in obj.iterSubTables())
    gt.LookupList.Lookup.insert(0,buildLookup([sub]))
    gt.LookupList.LookupCount=len(gt.LookupList.Lookup)
    for rec in gt.FeatureList.FeatureRecord:
        indexes=[idx+1 for idx in rec.Feature.LookupListIndex]
        if rec.FeatureTag=='ccmp':
            indexes.insert(0,0)
        rec.Feature.LookupListIndex=indexes
        rec.Feature.LookupCount=len(indexes)

def rename(font, style):
    t = font['name']
    family='Rethink Sans VN'
    weight = style.removesuffix('Italic')
    is_italic = style.endswith('Italic')
    clean = (weight + (' Italic' if is_italic else '')).strip()
    basic = weight in ('','Regular','Bold')
    ps='RethinkSansVN-'+style
    vals = {1: family if basic else family+' '+weight,
            2: clean if basic else ('Italic' if is_italic else 'Regular'),
            3: '1.302;VN;'+ps,4: family+' '+clean,5:'Version 1.302',6:ps,16:family,17:clean,
            0: t.getDebugName(0)+'; Poppins outlines copyright 2014–2018 Indian Type Foundry. Vietnamese diacritics adapted from SVN-Poppins (STYLEno.1 Fonts).',
            9: t.getDebugName(9)+' Vietnamese diacritics from SVN-Poppins by STYLEno.1 Fonts.'}
    records = {(n.platformID,n.platEncID,n.langID) for n in t.names if n.nameID==1}
    for platform, enc, lang in records:
        for key,value in vals.items():
            if (key==16 and value==vals[1]) or (key==17 and value==vals[2]):
                t.removeNames(nameID=key,platformID=platform,platEncID=enc,langID=lang)
                continue
            t.setName(value,key,platform,enc,lang)
    font['head'].fontRevision=1.302
    if is_italic:
        font['head'].macStyle |= 2
        font['OS/2'].fsSelection = (font['OS/2'].fsSelection | 1) & ~(1<<6)

def build(path, base_dir, donor_dir, output_dir):
    style = path.stem.split('-')[1]
    f = TTFont(base_dir / path, recalcTimestamp=False)
    if f['head'].unitsPerEm != 1000:
        raise ValueError(f'{path} must use 1000 units per em')
    d = TTFont(donor_dir / ('SVN-Poppins-'+style+'.ttf'))
    assert d['name'].getDebugName(1).startswith('SVN-Poppins')
    assert f['head'].unitsPerEm == d['head'].unitsPerEm == 1000
    cmap, dmap = f.getBestCmap().copy(), d.getBestCmap()
    glyf,metrics = f['glyf'],f['hmtx']
    target_set,donor_set = f.getGlyphSet(),d.getGlyphSet()
    gdef=f['GDEF'].table.GlyphClassDef.classDefs
    lookups=f['GPOS'].table.LookupList.Lookup
    bottom_sub, top_sub = (lookups[i].SubTable[0] for i in (4,6))
    slope=tan(radians(-f['post'].italicAngle))
    def target_anchor(name,is_below):
        sub=bottom_sub if is_below else top_sub
        a=sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index(name)].BaseAnchor[0]
        return a.XCoordinate,a.YCoordinate
    @lru_cache(None)
    def groups(c):
        return extract_accent_groups(d,c)
    @lru_cache(None)
    def top_move(letter):
        name = 'dotlessi' if letter=='i' else cmap[ord(letter)]
        x,ty = target_anchor(name,False)
        sy = d['OS/2'].sCapHeight if letter.isupper() else d['OS/2'].sxHeight
        tiled = groups(ud.normalize('NFC',letter+'\u0303'))['tone']
        x += slope*(midpoint_y(tiled)-sy)
        return otRound(x-midpoint_x(tiled)),ty-sy
    @lru_cache(None)
    def bottom_move(letter):
        x,_=target_anchor(cmap[ord(letter)],True)
        dots=groups(ud.normalize('NFC',letter+DOT))['tone']
        if letter=='y':
            # The descender occupies the ordinary bottom mark anchor.
            other = groups(ud.normalize('NFC','u'+DOT))['tone']
            x += (midpoint_x(dots)-d['hmtx'][dmap[ord('y')]][0]/2
                  -midpoint_x(other)+d['hmtx'][dmap[ord('u')]][0]/2)
        return otRound(x + slope*midpoint_y(dots)-midpoint_x(dots)),0
    @lru_cache(None)
    def horn_move(letter):
        s,t = dmap[ord(letter)],cmap[ord(letter)]
        sy,ty = d['glyf'][s].yMax, glyf[t].yMax
        probe = 26
        dx = right_at(target_set,t,ty-probe)-right_at(donor_set,s,sy-probe)
        return otRound(dx-3),ty-sy-4
    def put(name,obj,width):
        glyf[name]=obj
        obj.recalcBounds(glyf)
        metrics[name]=(width,obj.xMin)
    def map_char(c,name):
        cmap[ord(c)]=name
        for sub in f['cmap'].tables:
            if sub.isUnicode():
                sub.cmap[ord(c)]=name
    shapes={}
    def accent(contours,move):
        xs=[x for ring in contours for x,y,on in ring]
        ys=[y for ring in contours for x,y,on in ring]
        x0,y0=min(xs),min(ys)
        shape=tuple(tuple((x-x0,y-y0,on) for x,y,on in ring) for ring in contours)
        if shape not in shapes:
            name=f'vnmark{len(shapes):03d}'
            shapes[shape]=name
            put(name,simple(shape),0)
        return component(shapes[shape],x0+move[0],y0+move[1])
    inherits, chars = {}, []
    for vowel in VOWELS:
        for tone in TONES:
            char=ud.normalize('NFC',vowel+tone)
            decomp=ud.normalize('NFD',char)
            if len(decomp)<2:
                continue
            letter=decomp[0]
            body='dotlessi' if letter=='i' and tone!=DOT else cmap[ord(letter)]
            width=metrics[cmap[ord(char)] if ord(char) in cmap else body][0]
            cparts=[component(body, flags=0x400)]
            marks=groups(char)
            if marks.get('base'):
                move=horn_move(letter) if HORN in decomp else top_move(letter)
                cparts.append(accent(marks['base'],move))
            if marks.get('tone'):
                if tone==DOT:
                    cparts.append(accent(lighter_dot(marks['tone']),bottom_move(letter)))
                else:
                    cparts.append(accent(marks['tone'],top_move(letter)))
            assert len(cparts)>1,char
            name=glyph_name(char,cmap)
            if ord(char) not in cmap:
                ref=ud.normalize('NFC',letter+'\u0301')
                inherits[name]=cmap.get(ord(ref),body) if tone!=DOT else body
            put(name,composite(cparts),width)
            map_char(char,name)
            gdef[name]=1
            chars.append(char)
    # supply the three combining marks that the original Rethink didn't encode
    for mark,ref,kind in [('\u0309','ả','tone'),(DOT,'ạ','tone'),(HORN,'ư','base')]:
        if ord(mark) in cmap:
            continue
        pts=groups(ref)[kind]
        if mark==DOT:
            pts=lighter_dot(pts)
        body=ud.normalize('NFD',ref)[0]
        move=(horn_move(body) if mark==HORN else bottom_move(body) if mark==DOT else top_move(body))
        translated=[[(x+move[0],y+move[1],on) for x,y,on in ring] for ring in pts]
        name=glyph_name(mark,cmap)
        put(name,simple(translated),0)
        map_char(mark,name)
        gdef[name]=3
        if mark!=HORN:
            sub=bottom_sub if mark==DOT else top_sub
            mark_add(f,sub,name,*target_anchor(cmap[ord(body)],mark==DOT))
    normalize_gsub(f,cmap,chars)
    extend_kerning(f,inherits)
    os2=f['OS/2']
    os2.recalcUnicodeRanges(f)
    os2.ulCodePageRange1 |= (1<<8)
    os2.usWinAscent=max(os2.usWinAscent,max(glyf[cmap[ord(c)]].yMax for c in chars))
    os2.usWinDescent=max(os2.usWinDescent,max(-glyf[cmap[ord(c)]].yMin for c in chars))
    rename(f,style)
    out=output_dir/('RethinkSansVN-'+style+'.ttf')
    out.parent.mkdir(exist_ok=True)
    f.save(out)
    print(style,len(chars),'accented codepoints;',len(shapes),'distinct outlines',flush=True)

def main():
    parser = argparse.ArgumentParser(description='Build Rethink Sans VN 1.302 from upstream font sources.')
    parser.add_argument('--base-dir', type=Path, required=True, help='Directory containing the ten upstream Rethink Sans TTFs.')
    parser.add_argument('--donor-dir', type=Path, required=True, help='Directory containing the ten licensed SVN-Poppins TTFs.')
    parser.add_argument('--output-dir', type=Path, required=True, help='Directory to receive the generated TTFs.')
    args = parser.parse_args()

    styles = ('Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold',
              'Italic', 'MediumItalic', 'SemiBoldItalic', 'BoldItalic', 'ExtraBoldItalic')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for style in styles:
        build(Path(f'RethinkSans-{style}.ttf'), args.base_dir, args.donor_dir, args.output_dir)


if __name__ == '__main__':
    main()
