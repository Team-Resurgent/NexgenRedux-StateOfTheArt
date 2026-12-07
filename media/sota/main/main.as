// The intro of Spaceballs' State of the Art (1992), drawn natively from the disk's own shape data.
// Widescreen: the demo's 4:3 picture sits in the middle, 160 to 1120, and its backgrounds run on to the sides.

const float VBLANK = 50;          // the PAL Amiga's frames a second; shapes change on every other one
const int END = 961;              // the vblank on which the original moves on to its next part
// The holds below that cover disk loading are estimates.
const int CREDITS = 274;          // when the credits card follows the four word cards
const int PICTURE_AT = END + 415; // the full-screen picture, after the last card has paled away
const int PICTURE_OUT = PICTURE_AT + 226;
const int CARDS_END = PICTURE_OUT + 17;
const int DANCE_END = CARDS_END + 480;   // the pattern part, as long as the original's
const int STRIPS_END = DANCE_END + 150;  // the three rows of pictures
const int ECHO_END = STRIPS_END + 566;   // the dancer with echoes
const int GRID_END = ECHO_END + 422;     // the dancer over a colour grid
const int BRITE_END = GRID_END + 350;    // five echoes over a flickering pattern
const int STRIPS2_END = BRITE_END + 143; // the rows of pictures again
const int BLUE_END = STRIPS2_END + 848;  // the dancer in changing colours; length estimated
const int BROWN_END = BLUE_END + 715;    // the half-brite echoes again
const int FIRE_END = BROWN_END + 1618;   // and a third time, longer
const int MIRROR_END = FIRE_END + 816;   // layered shapes, between white flashes
const int LAST_END = MIRROR_END + 1041;  // half-brite echoes once more, paling to white
const int FINALE_END = LAST_END + 1385;  // the long last dance
const int ENDING_END = FINALE_END + 1716; // the last dancer, quickening and strobing; the music stops here
const int DEMO_END = ENDING_END + 500;    // the original stays on its closing picture; here it starts again
const int MUSIC_AT = 110;         // estimated: the original starts it once its tracks have loaded



// Where each of the data's positions across goes, worked out once, at the start: working one out as a part first needed
// it held the picture still for a moment on the Xbox.
array<float> wideAcross(8192), narrowAcross(8192), curveAcross(12288), cellAcross(24576);

void makeTables()
{
    Pictures spread;
    const float sx = 960.0f / 352 / 16;
    for (uint i = 0; i < 8192; i++)
    {
        narrowAcross[i] = 160 + i * sx;
        wideAcross[i] = spread.wide(160 + i * sx);
    }
    for (uint i = 0; i < 12288; i++)
        curveAcross[i] = spread.wide(160 + (int(i) - 2048) * sx);
    for (uint i = 0; i < 24576; i++)
        cellAcross[i] = i / 16.0f - 64;
}

// A file of numbers a part reads straight from, and the same on its way.
class Held
{
    Packed@ reader;
    Packed@ coming;
}

// The intro's pictures, already cut into trapezoids.
class Pictures
{
    Packed@ reader;
    array<uint> frames;
    bool widened = true;   // out to the sides of a wide screen, as wide() does it

    // Where a point across the 4:3 picture goes on the whole screen. The middle keeps its shape, and it is stretched
    // more and more outwards, so that whatever the picture's sides cut off runs off the screen instead.
    float wide(float x)
    {
        if (!widened)
            return x;
        float u = (x - 640) / 474;   // some drawings stop a couple of pixels short of the right side
        return 640 + 640 * u * (0.74f + 0.26f * u * u);
    }

    Packed@ coming;   // its file, on the way

    void open(Packed@ read)
    {
        @reader = read;
        @coming = null;
        reader.bigEndian = true;
        uint count = reader.readU16();
        frames.resize(count);
        for (uint i = 0; i < count; i++)
            frames[i] = reader.readU32();
    }

    void unload()
    {
        @reader = null;
        @coming = null;
        frames.resize(0);
    }


    // Four corners and a plane mask (1, 2 or 3) for each trapezoid of a picture. This runs for every picture shown,
    // and the Xbox is slow at script, so it does as little as it can for each.
    void decode(int index, array<Vec2> &inout corners, array<uint> &inout masks, float overlap = 0.5f)
    {
        if (index < 0 || index >= int(frames.length()))
        {
            corners.resize(0);
            masks.resize(0);
            return;
        }
        const float sx = 960.0f / 352 / 16, sy = 720.0f / 290 / 16;
        reader.position = frames[index];
        uint count = reader.readU16();
        // Each piece is grown a little over its neighbours, or the background shows through at the joins.
        reader.readTrapezoids(corners, masks, count, widened ? wideAcross : narrowAcross, sy, overlap);
    }

    // A picture of grid.pieces, its pieces already where they go on the screen.
    void pieces(int index, array<Vec2> &inout corners, array<uint> &inout tags)
    {
        reader.position = frames[index];
        uint count = reader.readU16();
        reader.readTrapezoids(corners, tags, count, cellAcross, 1.0f / 64);
    }
}

// The curved outlines for the modern look: each picture's shapes, point for point with the next picture's, blended and
// cut into triangles. The solid shapes in one list, the holes in them in another, drawn after.
class Curves
{
    Packed@ reader;
    array<uint> frames;
    array<Vec2> solid, holes;
    array<uint> solidTriangles, holeTriangles;
    float sway = 0;   // across, in design units
    float grown = 1.04f;   // larger from the foot of the screen, with room to sway
    array<Vec2> now, next, points;

    Packed@ coming;   // its file, on the way

    void open(Packed@ read)
    {
        @reader = read;
        @coming = null;
        reader.bigEndian = true;
        uint count = reader.readU16();
        frames.resize(count);
        for (uint i = 0; i < count; i++)
            frames[i] = reader.readU32();
    }

    void unload()
    {
        @reader = null;
        @coming = null;
        frames.resize(0);
    }

    // `t` of the way from picture `index` to the next. False if this picture has to be drawn the old way.
    bool blend(int index, float t, Pictures@ across)
    {
        solid.resize(0);
        holes.resize(0);
        solidTriangles.resize(0);
        holeTriangles.resize(0);
        if (index < 0 || index >= int(frames.length()))
            return false;
        reader.position = frames[index];
        uint count = reader.readU8();
        if (count == 255)
            return false;
        const float sx = 960.0f / 352 / 16, sy = 720.0f / 290 / 16;
        // Larger from the foot of the screen, so that nothing standing on it comes away from it.
        Vec2 scale(grown, grown), move(640 * (1 - grown) + sway, 720 * (1 - grown));
        for (uint shape = 0; shape < count; shape++)
        {
            bool hole = reader.readU8() != 0;
            uint n = reader.readU16();
            reader.readPoints(now, n, curveAcross, sy, -2048);
            reader.readPoints(next, n, curveAcross, sy, -2048);
            blendPoints(points, now, next, t, scale, move);
            array<uint>@ cut = triangulate(points);
            if (hole)
                add(holes, holeTriangles, points, cut);
            else
                add(solid, solidTriangles, points, cut);
        }
        return true;
    }

    void add(array<Vec2> &inout to, array<uint> &inout triangles, const array<Vec2> &in points, const array<uint>@ cut)
    {
        uint from = to.length();
        for (uint i = 0; i < points.length(); i++)
            to.insertLast(points[i]);
        for (uint i = 0; i < cut.length(); i++)
            triangles.insertLast(from + cut[i]);
    }
}

// An Amiga colour, 0x0RGB.
Color amiga(uint rgb)
{
    return Color(float((rgb >> 8) & 15) / 15, float((rgb >> 4) & 15) / 15, float(rgb & 15) / 15);
}

Color fade(uint from, uint to, int vblank, int start, int length)
{
    float t = float(vblank - start) / float(length);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    Color a = amiga(from), b = amiga(to);
    return Color(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t);
}

class Main : Screen
{
    Pictures pictures;
    // The HD look: the dancers' edges smoothed, a soft glow or shadow round them, and the rest.
    // The original Xbox has 64 MB for everything: it gets the plain look, and smaller pictures to work in.
    bool small = App::gpu == "d3d8";
    bool modern = !small;
    uint wideBy = small ? 640 : 1920, highBy = small ? 360 : 1080;
    string art = small ? "_sd.png" : "_hd.png";   // pictures: the Xbox has a set at half the size
    Curves danceCurves, blueCurves, finaleCurves;
    // Colour grids as tiny pictures, which the graphics chip does the blending of: the blocks, a point to each, out to
    // the sides in a mirror; and the colour where blocks meet, the mean of those that do.
    Texture@ blockMap = Assets::picture(21, 17);
    Texture@ behindMap = Assets::picture(22, 18);
    Texture@ insideMap = Assets::picture(22, 18);
    Effect@ look = Assets::effect("asset:modern.fx");
    Texture@ silhouette = Assets::picture(320, 180);   // small, so it is soft when drawn large
    Sound@ music = Assets::sound("asset:music.mod");
    Voice voice;
    array<Texture@> cards = { Assets::texture("asset:card1" + art), Assets::texture("asset:card2" + art),
                              Assets::texture("asset:card3" + art), Assets::texture("asset:card4" + art),
                              Assets::texture("asset:card5" + art) };
    Sound@ hit = Assets::sound("asset:hit.wav");
    Texture@ picture = Assets::texture("asset:picture" + art);
    Pictures dancers;
    Texture@ pattern = Assets::texture("asset:pattern" + art);
    Sound@ theme = Assets::sound("asset:main.ogg");
    Packed@ paths;
    Texture@ strips = Assets::texture("asset:strips" + art);
    Packed@ steps;
    Packed@ laterSteps;
    Pictures echoes;
    string echoFlags;
    array<uint> echoColours;
    array<Vec2> echoCorners;
    array<uint> echoMasks;
    int echoShown = -1;
    Pictures gridded;
    Packed@ gridColours;
    Held gridColoursHeld;
    array<Vec2> gridCorners;
    array<uint> gridMasks;
    int gridShown = -1;
    Pictures brites;
    array<uint> briteColours;
    array<Texture@> shades = { Assets::texture("asset:brite0" + art), Assets::texture("asset:brite1" + art),
                               Assets::texture("asset:brite2" + art), Assets::texture("asset:brite3" + art) };
    array<Vec2> briteCorners;
    array<uint> briteMasks;
    int briteShown = -1;
    Pictures browns;
    array<uint> brownColours;
    array<Texture@> brownShades = { Assets::texture("asset:brown0" + art), Assets::texture("asset:brown1" + art),
                                    Assets::texture("asset:brown2" + art), Assets::texture("asset:brown3" + art) };
    array<Vec2> brownCorners;
    array<uint> brownMasks;
    int brownShown = -1;
    Pictures fires;
    array<uint> fireColours;
    string fireFlags;
    array<Vec2> fireCorners;
    array<uint> fireMasks;
    int fireShown = -1;
    Pictures mirrors;
    array<uint> mirrorColours;
    array<Vec2> mirrorCorners;
    array<uint> mirrorMasks;
    int mirrorShown = -1;
    Pictures lasts;
    array<uint> lastColours;
    string lastFlags;
    array<Vec2> lastCorners;
    array<uint> lastMasks;
    int lastShown = -1;
    Pictures finales;
    Packed@ finaleColours;
    Held finaleColoursHeld;
    array<Vec2> finaleCorners;
    array<uint> finaleMasks;
    int finaleShown = -1;
    array<Color> finaleCells(15 * 17);
    Pictures endings;
    Packed@ endingSteps;
    Packed@ endingPaths;
    Texture@ closing = Assets::texture("asset:end" + art);
    array<Vec2> endingCorners;
    array<uint> endingMasks;
    int endingShown = -1;
    Pictures blues;
    Packed@ bluePaths;
    array<Texture@> blueMasks = { Assets::picture(wideBy, highBy), Assets::picture(wideBy, highBy),
                                  Assets::picture(wideBy, highBy) };
    Texture@ both = Assets::picture(wideBy, highBy);  // where the two copies of the pattern overlap
    bool themed = false;
    int card = -1;                // the title card showing, if any
    array<Vec2> corners;
    array<uint> masks;
    float time = 0;
    int vblank = 0;
    int shown = -1;
    bool playing = false;
    // The colour grids: the blocks' corners in their pictures, and the colour of each tag in grid.pieces.
    array<Vec2> mapCorners, gridPlaces;
    array<uint> cellColours, gridTriangles;
    array<Color> cellBehind, cellInside, amigaColours, dancerOnly;

    Main()
    {
        makeTables();
        makeGrid();
        @paths = Packed(Assets::read("asset:paths.bin"));
        paths.bigEndian = true;
        @steps = Packed(Assets::read("asset:strips.bin"));
        @laterSteps = Packed(Assets::read("asset:strips2.bin"));
        Packed brownPalette(Assets::read("asset:brown.pal"));
        brownPalette.bigEndian = true;
        for (uint i = 0; i < 32; i++)
            brownColours.insertLast(brownPalette.readU16());
        fireFlags = Assets::read("asset:fire.flags");
        Packed firePalette(Assets::read("asset:fire.pal"));
        firePalette.bigEndian = true;
        for (uint i = 0; i < 32; i++)
            fireColours.insertLast(firePalette.readU16());
        mirrors.widened = false;   // stretched its own way, evenly
        Packed mirrorPalette(Assets::read("asset:mirror.pal"));
        mirrorPalette.bigEndian = true;
        for (uint i = 0; i < 48; i++)
            mirrorColours.insertLast(mirrorPalette.readU16());
        lastFlags = Assets::read("asset:last.flags");
        Packed lastPalette(Assets::read("asset:last.pal"));
        lastPalette.bigEndian = true;
        for (uint i = 0; i < 64; i++)
            lastColours.insertLast(lastPalette.readU16());
        @endingSteps = Packed(Assets::read("asset:ending.steps"));
        endingSteps.bigEndian = true;
        @endingPaths = Packed(Assets::read("asset:ending.paths"));
        endingPaths.bigEndian = true;
        @bluePaths = Packed(Assets::read("asset:blue.paths"));
        bluePaths.bigEndian = true;
        Packed shadeColours(Assets::read("asset:brite.pal"));
        shadeColours.bigEndian = true;
        for (uint i = 0; i < 32; i++)
            briteColours.insertLast(shadeColours.readU16());
        echoFlags = Assets::read("asset:echo.flags");
        Packed colours(Assets::read("asset:echo.pal"));
        colours.bigEndian = true;
        for (uint i = 0; i < 32; i++)
            echoColours.insertLast(colours.readU16());
    }

    // The big files are only held around the parts that show them: all at once they left the Xbox too little memory to
    // start the tune. Each is asked for some seconds before its part and read in the background.
    void holdParts()
    {
        hold(pictures, "asset:intro.bin", 0, CARDS_END);
        hold(dancers, "asset:dance.bin", CARDS_END, STRIPS_END);
        hold(danceCurves, "asset:dance.curves", CARDS_END, STRIPS_END);
        hold(echoes, "asset:echo.bin", STRIPS_END, ECHO_END);
        hold(gridded, modern ? "asset:grid.bin" : "asset:grid.pieces", ECHO_END, GRID_END);
        hold(gridColoursHeld, "asset:grid.colours", ECHO_END, GRID_END);
        @gridColours = gridColoursHeld.reader;
        hold(brites, "asset:brite.bin", GRID_END, BRITE_END);
        hold(blues, "asset:blue.bin", STRIPS2_END, BLUE_END);
        hold(blueCurves, "asset:blue.curves", STRIPS2_END, BLUE_END);
        hold(browns, "asset:brown.bin", BLUE_END, BROWN_END);
        hold(fires, "asset:fire.bin", BROWN_END, FIRE_END);
        hold(mirrors, "asset:mirror.bin", FIRE_END, MIRROR_END);
        hold(lasts, "asset:last.bin", MIRROR_END, LAST_END);
        hold(finales, "asset:finale.bin", LAST_END, FINALE_END);
        hold(finaleCurves, "asset:finale.curves", LAST_END, FINALE_END);
        hold(finaleColoursHeld, "asset:finale.colours", LAST_END, FINALE_END);
        @finaleColours = finaleColoursHeld.reader;
        hold(endings, "asset:ending.bin", FINALE_END, DEMO_END);
    }

    // Whether a file needed from `need` until `to` should be asked for or held now.
    bool soon(int need, int to) { return vblank >= need - 300 && vblank < to; }

    void hold(Pictures@ part, const string &in name, int need, int to)
    {
        if (!soon(need, to))
        {
            part.unload();
            return;
        }
        if (part.reader !is null)
            return;
        if (part.coming is null)
            @part.coming = Assets::packedLater(name);
        if (vblank >= need)
            part.coming.wait();
        if (part.coming.ready)
            part.open(part.coming);
    }

    void hold(Curves@ part, const string &in name, int need, int to)
    {
        if (!soon(need, to))
        {
            part.unload();
            return;
        }
        if (part.reader !is null)
            return;
        if (part.coming is null)
            @part.coming = Assets::packedLater(name);
        if (vblank >= need)
            part.coming.wait();
        if (part.coming.ready)
            part.open(part.coming);
    }

    void hold(Held@ file, const string &in name, int need, int to)
    {
        if (!soon(need, to))
        {
            @file.reader = null;
            @file.coming = null;
            return;
        }
        if (file.reader !is null)
            return;
        if (file.coming is null)
            @file.coming = Assets::packedLater(name);
        if (vblank >= need)
            file.coming.wait();
        if (file.coming.ready)
        {
            @file.reader = file.coming;
            file.reader.bigEndian = true;
            @file.coming = null;
        }
    }

    // A soft halo of a colour round the shapes, to be drawn before them. White is a glow, black a shadow.
    void halo(Canvas@ c, const array<Vec2> &in points, const Color &in colour, float strength = 1)
    {
        if (!modern || points.length() < 4 || !c.beginPicture(silhouette, Color(1, 1, 1, 0)))
            return;
        c.design(1280, 720);
        for (uint i = 0; i + 3 < points.length(); i += 4)
        {
            array<Vec2> quad = { points[i], points[i + 1], points[i + 2], points[i + 3] };
            array<uint> two = { 0, 1, 2, 0, 2, 3 };
            c.mesh(null, quad, quad, White, two);
        }
        c.endPicture();
        spreadHalo(c, colour, strength);
    }

    // The same round curved outlines, so that it moves with them.
    void halo(Canvas@ c, Curves@ curves, const Color &in colour, float strength = 1)
    {
        if (!modern || curves.solidTriangles.length() == 0 || !c.beginPicture(silhouette, Color(1, 1, 1, 0)))
            return;
        c.design(1280, 720);
        c.mesh(null, curves.solid, curves.solid, White, curves.solidTriangles);
        c.blend = BlendNone;
        if (curves.holeTriangles.length() > 0)
            c.mesh(null, curves.holes, curves.holes, Color(1, 1, 1, 0), curves.holeTriangles);
        c.blend = BlendAlpha;
        c.endPicture();
        spreadHalo(c, colour, strength);
    }

    void spreadHalo(Canvas@ c, const Color &in colour, float strength)
    {
        screen(c);
        // Drawn many times, a little off each way: thickest close in.
        for (uint ring = 1; ring <= 3; ring++)
            for (uint turn = 0; turn < 8; turn++)
            {
                float angle = turn * 0.785398f + ring * 0.39f;
                c.image(silhouette, cos(angle) * ring * 6, sin(angle) * ring * 6, 1280, 720,
                        Color(colour.r, colour.g, colour.b, 0.07f * strength));
            }
    }

    // The colour grid's cells run into one another: the colour where cells meet is the mean of those that do.
    Color meeting(const array<Color> &in cells, int column, int row)
    {
        float r = 0, g = 0, b = 0;
        for (int j = row - 1; j <= row; j++)
            for (int i = column - 1; i <= column; i++)
            {
                int from = i < 0 ? -1 - i : i > 14 ? 29 - i : i;
                from = from < 0 ? 0 : from > 14 ? 14 : from;
                Color k = cells[(j < 0 ? 0 : j > 16 ? 16 : j) * 15 + from];
                r += k.r;
                g += k.g;
                b += k.b;
            }
        return Color(r / 4, g / 4, b / 4);
    }

    // The colour at a point of a cell, blended from its corners'.
    Color between(const array<Color> &in cells, int column, int row, const Vec2 &in point)
    {
        float u = within((point.x - 160) / (960.0f / 15) - column, 0, 1), v = within(point.y / (720.0f / 17) - row, 0, 1);
        Color a = meeting(cells, column, row), b = meeting(cells, column + 1, row);
        Color d = meeting(cells, column, row + 1), e = meeting(cells, column + 1, row + 1);
        return Color((a.r * (1 - u) + b.r * u) * (1 - v) + (d.r * (1 - u) + e.r * u) * v,
                     (a.g * (1 - u) + b.g * u) * (1 - v) + (d.g * (1 - u) + e.g * u) * v,
                     (a.b * (1 - u) + b.b * u) * (1 - v) + (d.b * (1 - u) + e.b * u) * v);
    }

    // The shapes that can be seen: some are painted in the background's own colour, and a halo would give them away.
    array<Vec2>@ seen(const array<Vec2> &in points, const array<uint> &in which, const array<uint> &in palette)
    {
        array<Vec2> kept;
        for (uint i = 0; i < which.length(); i++)
            if (palette[which[i]] != palette[0])
                for (uint j = 0; j < 4; j++)
                    kept.insertLast(points[i * 4 + j]);
        return kept;
    }

    // The camera: how far zoomed in, and how far it has drifted, as parts of the screen.
    float zoom = 1, driftX = 0, driftY = 0;

    // The design's screen. The plain look moves its camera here, with no shader to do it afterwards.
    void screen(Canvas@ c)
    {
        c.design(1280, 720);
        if (modern)
            return;
        c.clip(0, 0, 1280, 720);
        c.translate(640, 360);
        c.scale(zoom, zoom);
        c.translate(-640 - driftX * 1280, -360 - driftY * 720);
    }

    // Draws the part on show with the camera on it, and the flash between parts.
    void draw(Canvas@ c)
    {
        // Not over the cards, the words, the cube or the pictures: lettering stays as sharp and still as it is.
        bool words = (vblank >= DANCE_END && vblank < STRIPS_END) || (vblank >= BRITE_END && vblank < STRIPS2_END);
        bool cube = vblank >= FIRE_END && vblank < MIRROR_END;
        bool dancing = (vblank < END || (vblank >= CARDS_END && vblank < ENDING_END && !words)) && !cube;

        // A slow drift, which the zoom leaves room for, and into each new part a flash and a lurch.
        float cut = transition();
        zoom = (dancing ? 1.02f : 1) + 0.07f * cut;
        driftX = dancing ? 0.008f * sin(time * 0.43f) : 0;
        driftY = dancing ? 0.007f * sin(time * 0.31f + 1) : 0;
        drawPart(c);
        float flash = 0.85f * cut * cut;
        if (!modern)
        {
            if (flash > 0)
            {
                c.design(1280, 720);
                c.rect(0, 0, 1280, 720, Color(1, 1, 1, flash));
            }
            return;
        }
        look.set(0, zoom);
        look.set(1, driftX);
        look.set(2, driftY);
        look.set(3, flash);
        look.set(4, dancing ? 1.0f : 0.0f);
        c.effect(look);
    }

    // 1 as a part gives way to the next, dying away to either side.
    float transition()
    {
        array<int> cuts = { CARDS_END, DANCE_END, STRIPS_END, ECHO_END, GRID_END, BRITE_END, STRIPS2_END, BLUE_END,
                            BROWN_END, FIRE_END, MIRROR_END, FINALE_END };
        float now = time * VBLANK, most = 0;
        for (uint i = 0; i < cuts.length(); i++)
        {
            float from = now - cuts[i];
            float near = from < 0 ? 1 + from / 5 : 1 - from / 14;   // quicker in than out
            if (near > most)
                most = near;
        }
        return most;
    }

    // Nearer than what is behind them, the curved dancers are a little larger and sway against it.
    void stand(Curves@ curves)
    {
        curves.sway = 14 * sin(time * 0.7f);
    }

    void update(float dt)
    {
        time += dt;
        // The pictures keep to the music: a stalled frame drops time, but the tune plays on.
        if ((playing || themed) && voice.playing)
        {
            float heard = (themed ? CARDS_END : MUSIC_AT) / float(VBLANK) + voice.position;
            if (heard - time > 0.05f || time - heard > 0.05f)
                time = heard;
        }
        vblank = int(time * VBLANK);
        if (!playing && vblank >= MUSIC_AT && vblank < END && music.ready)
        {
            voice = music.playMusic(1, 0, false);
            playing = true;
        }
        // Past what is ported: start again.
        if (vblank >= DEMO_END)
        {
            endingShown = -1;
            finaleShown = -1;
            lastShown = -1;
            mirrorShown = -1;
            fireShown = -1;
            brownShown = -1;
            voice.stop(0);
            briteShown = -1;
            echoShown = -1;
            gridShown = -1;
            themed = false;
            time = 0;
            vblank = 0;
            shown = -1;
            card = -1;
            playing = false;
        }

        holdParts();
        if (vblank >= ENDING_END && themed)
            voice.stop(0);
        if (vblank >= CARDS_END)
        {
            card = -1;
            if (!themed && theme.ready)
            {
                voice = theme.playMusic(1, 0, false);
                themed = true;
            }
            if (vblank >= BLUE_END)
                return;
            if (vblank >= STRIPS2_END)
            {
                blues.decode(blueNumber(vblank - STRIPS2_END) - 1, corners, masks, 0);
                return;
            }
            dancers.decode((vblank - CARDS_END) / 2 < int(dancers.frames.length()) ? (vblank - CARDS_END) / 2
                                                                                   : int(dancers.frames.length()) - 1,
                           corners, masks, 0);
            return;
        }

        if (vblank >= END)
        {
            if (playing)
            {
                voice.stop(0);
                playing = false;
            }
            int since = vblank - END;
            int now = since >= CREDITS ? 4 : since < 213 ? since / 71 : 3;
            if (now != card)
            {
                card = now;
                if (card < 4)
                    hit.play((40 + 8 * card) / 64.0f);
            }
            return;
        }

        int tick = vblank / 2;
        if (tick == shown)
            return;
        shown = tick;
        pictures.decode(tick - 1, corners, masks);
    }

    void drawPart(Canvas@ c)
    {
        screen(c);
        if (vblank >= ENDING_END)
        {
            drawClosing(c);
            return;
        }
        if (vblank >= FINALE_END)
        {
            drawEnding(c);
            return;
        }
        if (vblank >= LAST_END)
        {
            drawFinale(c);
            return;
        }
        if (vblank >= MIRROR_END)
        {
            drawLast(c);
            return;
        }
        if (vblank >= FIRE_END)
        {
            drawMirror(c);
            return;
        }
        if (vblank >= BROWN_END)
        {
            drawFire(c);
            return;
        }
        if (vblank >= BLUE_END)
        {
            drawBrown(c);
            return;
        }
        if (vblank >= STRIPS2_END)
        {
            drawBlue(c);
            return;
        }
        if (vblank >= BRITE_END)
        {
            drawStrips(c, laterSteps, vblank - BRITE_END);
            return;
        }
        if (vblank >= GRID_END)
        {
            drawBrite(c);
            return;
        }
        if (vblank >= ECHO_END)
        {
            drawGrid(c);
            return;
        }
        if (vblank >= STRIPS_END)
        {
            drawEchoes(c);
            return;
        }
        if (vblank >= DANCE_END)
        {
            drawStrips(c, steps, vblank - DANCE_END);
            return;
        }
        if (vblank >= CARDS_END)
        {
            drawDance(c);
            return;
        }
        if (card >= 0)
        {
            if (vblank >= PICTURE_AT)
                drawPicture(c);
            else
                drawCard(c);
            return;
        }

        Color background = amiga(0x102);
        Color one = vblank < 60 ? amiga(0xFFF) : fade(0xFFF, 0x214, vblank, 60, 32);
        Color two = vblank < 579 ? background : amiga(0x214);
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.rect(0, 0, 1280, 720, background);

        // Where both planes cover, the third colour.
        Color three = vblank < 116 ? one : vblank < 389 ? fade(0x214, 0x103, vblank, 116, 6)
                                                        : fade(0x103, 0x214, vblank, 389, 10);
        array<Color> colors = { background, one, two, three };
        array<Vec2> visible;
        for (uint i = 0; i < masks.length(); i++)
        {
            Color k = colors[masks[i]];
            if (k.r != background.r || k.g != background.g || k.b != background.b)
                for (uint j = 0; j < 4; j++)
                    visible.insertLast(corners[i * 4 + j]);
        }
        halo(c, visible, one);
        for (uint i = 0; i < masks.length(); i++)
        {
            array<Vec2> quad = { corners[i * 4], corners[i * 4 + 1], corners[i * 4 + 2], corners[i * 4 + 3] };
            array<uint> triangles = { 0, 1, 2, 0, 2, 3 };
            Color k = colors[masks[i]];
            array<Color> tint = { k, k, k, k };
            c.mesh(null, quad, quad, White, triangles, tint);
        }
    }

    // The first four flash up and fade to black; the fifth fades in and stays.
    void drawCard(Canvas@ c)
    {
        int since = vblank - END - (card < 4 ? card * 71 : CREDITS);
        int step = since / 2;
        float light = card < 4 ? 1 - step / 22.0f : step / 7.0f;
        light = light < 0 ? 0 : light > 1 ? 1 : light;
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.image(cards[card], 0, 0, 1280, 720, Color(light, light, light));
        // The last card pales to its own background before the picture.
        if (card == 4 && vblank >= PICTURE_AT - 30)
        {
            Color pale = amiga(0xDEF);
            pale.a = (vblank - (PICTURE_AT - 30)) / 30.0f;
            c.rect(0, 0, 1280, 720, pale);
        }
    }

    // In from the pale colour, a hold, and out to black.
    void drawPicture(Canvas@ c)
    {
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        float arrived = (vblank - PICTURE_AT) / 21.0f;
        float light = vblank < PICTURE_OUT ? 1 : 1 - (vblank - PICTURE_OUT) / 16.0f;
        light = light < 0 ? 0 : light;
        if (arrived < 1)
            c.rect(0, 0, 1280, 720, amiga(0xAEF));
        c.image(picture, 0, 0, 1280, 720, Color(light, light, light, arrived < 1 ? arrived : 1));
    }

    uint path(uint at) { paths.position = at; return paths.readU16(); }

    // Where in the pattern each point of the stage looks, with a copy shifted by (x, y) of the pattern's pixels.
    array<Vec2>@ shifted(const array<Vec2> &in points, float x, float y)
    {
        array<Vec2> uvs(points.length());
        for (uint i = 0; i < points.length(); i++)
            uvs[i] = Vec2(((points[i].x - 160) * 352 / 960 + 64 + x) / 768, (points[i].y * 290 / 720 + y) / 512);
        return uvs;
    }

    // Fills triangles with the two copies of the pattern: one colour where only the first is set, one where only the
    // second is, and one where both are. Neither is black, as on the Amiga.
    void mix(Canvas@ c, const array<Vec2> &in points, const array<uint> &in triangles, float x, float ya, float yb,
             uint first, uint second, uint overlap, float light)
    {
        Color a = amiga(first), b = amiga(second), ab = amiga(overlap);
        Color most(a.r > b.r ? a.r : b.r, a.g > b.g ? a.g : b.g, a.b > b.b ? a.b : b.b);
        array<Vec2> whole(points.length());
        for (uint i = 0; i < points.length(); i++)
            whole[i] = Vec2(points[i].x / 1280, points[i].y / 720);

        c.blend = BlendNone;
        c.mesh(pattern, points, shifted(points, x, ya), Color(a.r * light, a.g * light, a.b * light), triangles);
        c.blend = BlendLighten;
        c.mesh(pattern, points, shifted(points, 0, yb), Color(b.r * light, b.g * light, b.b * light), triangles);
        // Put the overlap right: take away what is too much, then add what is missing.
        c.blend = BlendSubtract;
        c.mesh(both, points, whole, Color(light * over(most.r, ab.r), light * over(most.g, ab.g),
                                          light * over(most.b, ab.b)), triangles);
        c.blend = BlendAdd;
        c.mesh(both, points, whole, Color(light * over(ab.r, most.r), light * over(ab.g, most.g),
                                          light * over(ab.b, most.b)), triangles);
        c.blend = BlendAlpha;
    }

    float over(float a, float b) { return a > b ? a - b : 0; }

    void drawDance(Canvas@ c)
    {
        int since = vblank - CARDS_END;
        uint n = since + 1;
        float x = path(6 * n % 1000), ya = path(1000 + 4 * n % 954), yb = path(1000 + 6 * n % 954);
        float rise = (since - 20) / 16.0f, fall = (since - 460) / 16.0f;
        rise = rise < 0 ? 0 : rise > 1 ? 1 : rise;
        float light = fall < 0 ? rise : fall > 1 ? 0 : 1 - fall;

        array<Vec2> stage = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        if (c.beginPicture(both, Color(0, 0, 0)))
        {
            c.design(1280, 720);
            array<Vec2> all = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
            c.mesh(pattern, all, shifted(stage, x, ya), White, two);
            c.blend = BlendMultiply;
            c.mesh(pattern, all, shifted(stage, 0, yb), White, two);
            c.blend = BlendAlpha;
            c.endPicture();
        }

        screen(c);
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        mix(c, stage, two, x, ya, yb, 0x170, 0x707, 0x711, light);

        array<uint> triangles;
        for (uint i = 0; i < masks.length() && i < 1024; i++)
        {
            uint at = i * 4;
            triangles.insertLast(at); triangles.insertLast(at + 1); triangles.insertLast(at + 2);
            triangles.insertLast(at); triangles.insertLast(at + 2); triangles.insertLast(at + 3);
        }
        float at = (time * VBLANK - CARDS_END) / 2;
        int last = danceCurves.frames.length() - 1;
        stand(danceCurves);
        if (danceCurves.blend(at < last ? int(at) : last, at < last ? at - int(at) : 0, pictures))
        {
            halo(c, danceCurves, Color(0, 0, 0), light);
            if (danceCurves.solidTriangles.length() > 0)
                mix(c, danceCurves.solid, danceCurves.solidTriangles, x, ya, yb, 0xD00, 0xD70, 0xBB0, light);
            if (danceCurves.holeTriangles.length() > 0)
                mix(c, danceCurves.holes, danceCurves.holeTriangles, x, ya, yb, 0x170, 0x707, 0x711, light);
        }
        else if (triangles.length() > 0)
        {
            halo(c, corners, Color(0, 0, 0), light);
            mix(c, corners, triangles, x, ya, yb, 0xD00, 0xD70, 0xBB0, light);
        }
    }

    // The pattern copies as three masks that never overlap: only the first set, only the second, and both.
    void masksOfPattern(Canvas@ c, float x, float ya, float yb)
    {
        array<Vec2> stage = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<Vec2> all = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        array<Vec2>@ a = shifted(stage, x, ya);
        array<Vec2>@ b = shifted(stage, 0, yb);
        for (uint i = 0; i < 3; i++)
        {
            if (!c.beginPicture(blueMasks[i], Color(0, 0, 0)))
                continue;
            c.design(1280, 720);
            c.mesh(pattern, all, i == 1 ? b : a, White, two);
            c.blend = i == 2 ? BlendMultiply : BlendSubtract;
            c.mesh(pattern, all, i == 1 ? a : b, White, two);
            c.blend = BlendAlpha;
            c.endPicture();
        }
    }

    // Fills triangles with four colours: by neither copy, the first, the second and both.
    void four(Canvas@ c, const array<Vec2> &in points, const array<uint> &in triangles, const array<uint> &in colours)
    {
        array<Vec2> whole(points.length());
        array<Color> flat(points.length());
        Color base = amiga(colours[0]);
        for (uint i = 0; i < points.length(); i++)
        {
            whole[i] = Vec2(points[i].x / 1280, points[i].y / 720);
            flat[i] = base;
        }
        c.blend = BlendNone;
        c.mesh(null, points, points, White, triangles, flat);
        for (uint i = 0; i < 3; i++)
        {
            Color k = amiga(colours[i + 1]);
            c.blend = BlendAdd;
            c.mesh(blueMasks[i], points, whole, Color(over(k.r, base.r), over(k.g, base.g), over(k.b, base.b)),
                   triangles);
            c.blend = BlendSubtract;
            c.mesh(blueMasks[i], points, whole, Color(over(base.r, k.r), over(base.g, k.g), over(base.b, k.b)),
                   triangles);
        }
        c.blend = BlendAlpha;
    }

    void drawBlue(Canvas@ c)
    {
        int since = vblank - STRIPS2_END;
        uint n = since + 2;
        float x = bluePath(6 * n % 1000), ya = bluePath(1000 + 4 * n % 954), yb = bluePath(1000 + 6 * n % 954);
        masksOfPattern(c, x, ya, yb);
        screen(c);
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));

        // The picture number decides the colours: every 11th they are negated, as the original does.
        int number = blueNumber(since);
        if (number < 3)
            return;
        array<uint> palette = { 0x000, 0x06A, 0xFF5, 0x07A, 0xFF5, 0x08A, 0xFF5, 0x600 };
        bool negated = ((number - 1) / 11) % 2 == 1;
        int faded = since - 828;
        faded = faded < 0 ? 0 : faded > 16 ? 16 : faded;
        for (uint i = 0; i < 8; i++)
        {
            if (faded > 0 && (i == 1 || i == 2 || i == 4 || i == 6))
                palette[i] = dim(palette[i], 16 - faded);
            else if (negated)
                palette[i] = (0x1000 - palette[i]) & 0xFFF;
        }

        array<Vec2> stage = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        array<uint> behind = { palette[0], palette[2], palette[4], palette[6] };
        four(c, stage, two, behind);
        float shine = (16 - faded) / 16.0f;
        if (modern)
            shimmer(c, negated, shine);

        array<uint> triangles;
        for (uint i = 0; i < masks.length() && i < 1024; i++)
        {
            uint at = i * 4;
            triangles.insertLast(at); triangles.insertLast(at + 1); triangles.insertLast(at + 2);
            triangles.insertLast(at); triangles.insertLast(at + 2); triangles.insertLast(at + 3);
        }
        array<uint> inside = { palette[1], palette[3], palette[5], palette[7] };
        float at = (time * VBLANK - STRIPS2_END) * 376 / (BLUE_END - STRIPS2_END);
        stand(blueCurves);
        if (blueCurves.blend(number - 1, number < 376 ? at - int(at) : 0, pictures))
        {
            halo(c, blueCurves, Color(0, 0, 0));
            if (blueCurves.solidTriangles.length() > 0)
                four(c, blueCurves.solid, blueCurves.solidTriangles, inside);
            if (blueCurves.holeTriangles.length() > 0)
                four(c, blueCurves.holes, blueCurves.holeTriangles, behind);
            if (modern && blueCurves.holeTriangles.length() > 0)
                shimmerOn(c, blueCurves.holes, blueCurves.holeTriangles, negated, shine);
        }
        else if (triangles.length() > 0)
        {
            halo(c, corners, Color(0, 0, 0));
            four(c, corners, triangles, inside);
        }
    }

    // Where the two copies of the rings overlap, waves of another colour run out from the middle: orange through
    // the yellow, and cyan through the blue when the colours are negated.
    void shimmer(Canvas@ c, bool negated, float strength)
    {
        const int across = 32, down = 18;
        array<Vec2> points;
        array<uint> triangles;
        for (int y = 0; y <= down; y++)
            for (int x = 0; x <= across; x++)
                points.insertLast(Vec2(x * 1280.0f / across, y * 720.0f / down));
        for (int y = 0; y < down; y++)
            for (int x = 0; x < across; x++)
            {
                uint at = y * (across + 1) + x, below = at + across + 1;
                triangles.insertLast(at); triangles.insertLast(at + 1); triangles.insertLast(below + 1);
                triangles.insertLast(at); triangles.insertLast(below + 1); triangles.insertLast(below);
            }
        shimmerOn(c, points, triangles, negated, strength);
    }

    void shimmerOn(Canvas@ c, const array<Vec2> &in points, const array<uint> &in triangles, bool negated,
                   float strength)
    {
        array<Vec2> whole(points.length());
        array<Color> waves(points.length());
        for (uint i = 0; i < points.length(); i++)
        {
            float dx = points[i].x - 640, dy = points[i].y - 360;
            float wave = 0.5f + 0.5f * sin(sqrt(dx * dx + dy * dy) * 0.018f - time * 6);
            whole[i] = Vec2(points[i].x / 1280, points[i].y / 720);
            waves[i] = Color(0, 0.65f * wave * strength, 0);
        }
        c.blend = negated ? BlendAdd : BlendSubtract;
        c.mesh(blueMasks[2], points, whole, White, triangles, waves);
        c.blend = BlendAlpha;
    }

    // The original draws 376 pictures, at a rate its own speed sets; spread evenly over the part here.
    int blueNumber(int since)
    {
        int number = 1 + since * 376 / (BLUE_END - STRIPS2_END);
        return number > 376 ? 376 : number;
    }

    float bluePath(uint at) { bluePaths.position = at; return bluePaths.readU16(); }

    uint dim(uint colour, int sixteenths)
    {
        return (((colour >> 8) & 15) * sixteenths / 16) << 8 | (((colour >> 4) & 15) * sixteenths / 16) << 4 |
               ((colour & 15) * sixteenths / 16);
    }

    void drawStrips(Canvas@ c, Packed@ steps, int since)
    {
        steps.position = uint(since) * 4;
        array<uint> row = { steps.readU8(), steps.readU8(), steps.readU8() };
        uint palette = steps.readU8();

        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.rect(0, 0, 1280, 720, amiga(palette == 0 ? 0x000 : 0xEFF));
        const float sx = 960.0f / 352, sy = 720.0f / 290;
        for (uint i = 0; i < 3; i++)
        {
            float left = 160 + 64 * sx, top = (68 + 46 * i) * sy;
            array<Vec2> quad = { Vec2(left, top), Vec2(left + 224 * sx, top), Vec2(left + 224 * sx, top + 46 * sy),
                                 Vec2(left, top + 46 * sy) };
            // Three words to a row of the picture, one palette's after the other's. Half a texel in, or the next
            // word bleeds into the edge as a line.
            uint n = palette * 21 + row[i];
            float u = (n % 3) / 3.0f + 0.5f / 2016, v = (n / 3) / 14.0f + 0.5f / 1932;
            float u1 = u + 1 / 3.0f - 1.0f / 2016, v1 = v + 1 / 14.0f - 1.0f / 1932;
            array<Vec2> uvs = { Vec2(u, v), Vec2(u1, v), Vec2(u1, v1), Vec2(u, v1) };
            array<uint> triangles = { 0, 1, 2, 0, 2, 3 };
            c.mesh(strips, quad, uvs, White, triangles);
        }
    }

    void drawEchoes(Canvas@ c)
    {
        int tick = (vblank - STRIPS_END) / 2;
        if (tick >= int(echoes.frames.length()))
            tick = echoes.frames.length() - 1;
        if (tick != echoShown)
        {
            echoes.decode(tick, echoCorners, echoMasks);
            echoShown = tick;
        }
        Packed flags(echoFlags);
        flags.position = tick;
        bool inverted = flags.readU8() != 0;

        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.rect(0, 0, 1280, 720, amiga(inverted ? echoColours[0] ^ 0xFFF : echoColours[0]));
        if (modern)
            halo(c, seen(echoCorners, echoMasks, echoColours), Color(0, 0, 0), 0.35f);   // faint, or the echoes stand out
        fill(c, echoCorners, echoMasks, echoColours, inverted ? 0xFFF : 0);
    }

    // The blocks of a colour grid running into one another, out to the sides in a mirror.
    void blocks(Canvas@ c, const array<Color> &in cells)
    {
        const float wide = 960.0f / 15, high = 720.0f / 17;
        for (int row = 0; row < 17; row++)
            for (int column = -3; column < 18; column++)
            {
                float x = 160 + column * wide, y = row * high;
                array<Vec2> square = { Vec2(x, y), Vec2(x + wide, y), Vec2(x + wide, y + high), Vec2(x, y + high) };
                array<Color> tints = { meeting(cells, column, row), meeting(cells, column + 1, row),
                                       meeting(cells, column + 1, row + 1), meeting(cells, column, row + 1) };
                array<uint> halves = { 0, 1, 2, 0, 2, 3 };
                c.mesh(null, square, square, White, halves, tints);
            }
    }

    void drawGrid(Canvas@ c)
    {
        int tick = (vblank - ECHO_END) / 2;
        if (tick >= int(gridded.frames.length()))
            tick = gridded.frames.length() - 1;
        if (!modern)
        {
            drawPlainGrid(c, tick);
            return;
        }
        if (tick != gridShown)
        {
            gridded.decode(tick, gridCorners, gridMasks);
            gridShown = tick;
        }
        // The colours of each cell behind, then of each cell inside the echo.
        const uint cells = 15 * 17;
        array<Color> behind(cells), inside(cells);
        gridColours.position = tick * cells * 4;
        for (uint i = 0; i < cells; i++)
            behind[i] = amiga(gridColours.readU16());
        for (uint i = 0; i < cells; i++)
            inside[i] = amiga(gridColours.readU16());

        const float wide = 960.0f / 15, high = 720.0f / 17;
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        blocks(c, behind);

        halo(c, gridCorners, Color(0, 0, 0), 0.35f);
        for (uint i = 0; i < gridMasks.length(); i++)
        {
            array<Vec2> quad = { gridCorners[i * 4], gridCorners[i * 4 + 1], gridCorners[i * 4 + 2],
                                 gridCorners[i * 4 + 3] };
            // The dancer, with or without the echo under it, is black.
            if (gridMasks[i] != 2)
            {
                array<uint> two = { 0, 1, 2, 0, 2, 3 };
                c.mesh(null, quad, quad, Color(0, 0, 0), two);
                continue;
            }
            // The echo takes its colour from the cell it is in, so cut it where the cells change.
            float top = quad[0].y, bottom = quad[3].y;
            for (float y = top; y < bottom;)
            {
                int row = int(y / high);
                float next = (row + 1) * high;
                if (next > bottom || next <= y)
                    next = bottom;
                float a = (y - top) / (bottom - top), b = (next - top) / (bottom - top);
                float l0 = quad[0].x + (quad[3].x - quad[0].x) * a, r0 = quad[1].x + (quad[2].x - quad[1].x) * a;
                float l1 = quad[0].x + (quad[3].x - quad[0].x) * b, r1 = quad[1].x + (quad[2].x - quad[1].x) * b;
                int first = int(((l0 < l1 ? l0 : l1) - 160) / wide + 3) - 3;
                int last = int(((r0 > r1 ? r0 : r1) - 160) / wide);
                for (int column = first; column <= last; column++)
                {
                    if (column < -3 || column > 17 || row < 0 || row > 16)
                        continue;
                    int cell = column < 0 ? -1 - column : column > 14 ? 29 - column : column;
                    float x0 = 160 + column * wide, x1 = x0 + wide;
                    array<Vec2> piece = { Vec2(within(l0, x0, x1), y), Vec2(within(r0, x0, x1), y),
                                          Vec2(within(r1, x0, x1), next), Vec2(within(l1, x0, x1), next) };
                    array<uint> two = { 0, 1, 2, 0, 2, 3 };
                    array<Color> tints(4);
                    for (uint k = 0; k < 4; k++)
                        tints[k] = between(inside, column, row, piece[k]);
                    c.mesh(null, piece, piece, White, two, tints);
                }
                y = next;
            }
        }
    }

    void makeGrid()
    {
        const uint cells = 15 * 17;
        amigaColours.resize(4096);
        for (uint i = 0; i < 4096; i++)
            amigaColours[i] = amiga(i);
        for (int row = 0; row < 17; row++)
            for (int column = -3; column < 18; column++)
            {
                float x = column + 3, y = row;
                mapCorners.insertLast(Vec2(x, y));
                mapCorners.insertLast(Vec2(x + 1, y));
                mapCorners.insertLast(Vec2(x + 1, y + 1));
                mapCorners.insertLast(Vec2(x, y + 1));
                cellColours.insertLast(row * 15 + (column < 0 ? -1 - column : column > 14 ? 29 - column : column));
            }
        dancerOnly.resize(cells + 1);
        for (uint i = 0; i < cells; i++)
            dancerOnly[i] = Color(0, 0, 0, 0);
        dancerOnly[cells] = Color(0, 0, 0);
        cellBehind.resize(cells);
        cellInside.resize(cells + 1);
        cellInside[cells] = Color(0, 0, 0);
    }

    // The Xbox's grid: its pieces are already cut, and the echo is filled from a picture of the colours inside.
    void drawPlainGrid(Canvas@ c, int tick)
    {
        const uint cells = 15 * 17;
        if (tick != gridShown)
        {
            gridded.pieces(tick, gridCorners, gridMasks);
            gridColours.position = tick * cells * 4;
            for (uint i = 0; i < cells; i++)
                cellBehind[i] = amigaColours[gridColours.readU16() & 4095];
            for (uint i = 0; i < cells; i++)
                cellInside[i] = amigaColours[gridColours.readU16() & 4095];
            places(gridPlaces, gridCorners);
            quadsAsTriangles(gridTriangles, gridMasks.length());
            gridShown = tick;
        }
        map(c, behindMap, cellBehind);
        map(c, insideMap, cellInside);
        screen(c);
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        stretch(c, behindMap);
        if (gridMasks.length() == 0)
            return;
        // Every piece from the picture, then the dancer's own black over it.
        c.mesh(insideMap, gridCorners, gridPlaces, White, gridTriangles);
        c.quads(gridCorners, gridMasks, dancerOnly);
    }

    // Two triangles for each four-cornered piece, as many as there are pieces.
    void quadsAsTriangles(array<uint> &inout triangles, uint quads)
    {
        for (uint i = triangles.length() / 6; i < quads; i++)
        {
            uint at = i * 4;
            triangles.insertLast(at); triangles.insertLast(at + 1); triangles.insertLast(at + 2);
            triangles.insertLast(at); triangles.insertLast(at + 2); triangles.insertLast(at + 3);
        }
        triangles.resize(quads * 6);
    }

    float within(float x, float low, float high) { return x < low ? low : x > high ? high : x; }

    void fill(Canvas@ c, const array<Vec2> &in corners, const array<uint> &in masks, const array<uint> &in palette,
              uint flip)
    {
        array<Color> shade(palette.length());
        for (uint i = 0; i < palette.length(); i++)
            shade[i] = amiga(palette[i] ^ flip);
        c.quads(corners, masks, shade);
    }

    void drawEnding(Canvas@ c)
    {
        int since = vblank - FINALE_END;
        endingSteps.position = since / 2 * 20;
        int number = endingSteps.readU16();
        bool on = endingSteps.readU16() != 0;
        array<uint> palette(8);
        for (uint i = 0; i < 8; i++)
            palette[i] = endingSteps.readU16();
        if (number != endingShown)
        {
            endings.decode(number, endingCorners, endingMasks, 0);
            endingShown = number;
        }

        uint n = since + 2;
        float x = endingPath(6 * n % 1000), ya = endingPath(1000 + 4 * n % 954), yb = endingPath(1000 + 6 * n % 954);
        masksOfPattern(c, x, ya, yb);
        screen(c);
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        // Switched off, the screen is all the first colour.
        if (!on)
        {
            c.rect(0, 0, 1280, 720, amiga(palette[0]));
            return;
        }

        array<Vec2> stage = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        array<uint> behind = { palette[0], palette[2], palette[4], palette[6] };
        four(c, stage, two, behind);

        array<uint> triangles;
        for (uint i = 0; i < endingMasks.length() && i < 1024; i++)
        {
            uint at = i * 4;
            triangles.insertLast(at); triangles.insertLast(at + 1); triangles.insertLast(at + 2);
            triangles.insertLast(at); triangles.insertLast(at + 2); triangles.insertLast(at + 3);
        }
        array<uint> inside = { palette[1], palette[3], palette[5], palette[7] };
        halo(c, endingCorners, Color(0, 0, 0));
        if (triangles.length() > 0)
            four(c, endingCorners, triangles, inside);
    }

    float endingPath(uint at) { endingPaths.position = at; return endingPaths.readU16(); }

    // The closing picture comes out of white.
    void drawClosing(Canvas@ c)
    {
        float arrived = (vblank - ENDING_END) / 14.0f;
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.rect(0, 0, 1280, 720, Color(1, 1, 1));
        c.image(closing, 160, 0, 960, 720 * 280.0f / 290);
        if (arrived < 1)
            c.rect(0, 0, 1280, 720, Color(1, 1, 1, 1 - arrived));
    }

    // The long last dance: only the dancer's outline, over blocks of colour that keep changing.
    void drawFinale(Canvas@ c)
    {
        int tick = (vblank - LAST_END) / 2;
        if (tick >= int(finales.frames.length()))
            tick = finales.frames.length() - 1;
        if (tick != finaleShown)
        {
            finales.decode(tick, finaleCorners, finaleMasks);
            finaleBlocks(tick);
            finaleShown = tick;
        }
        map(c, behindMap, finaleCells);
        screen(c);
        stretch(c, behindMap);

        float at = (time * VBLANK - LAST_END) / 2;
        int last = finaleCurves.frames.length() - 1;
        stand(finaleCurves);
        if (finaleCurves.blend(at < last ? int(at) : last, at < last ? at - int(at) : 0, pictures))
        {
            outline(c, finaleCurves.solid, finaleCurves.solidTriangles);
            outline(c, finaleCurves.holes, finaleCurves.holeTriangles);
            return;
        }
        // A few pictures have no curves: their pieces do the same, all at once.
        array<uint> triangles;
        for (uint i = 0; i < finaleMasks.length() && i < 1024; i++)
        {
            uint n = i * 4;
            triangles.insertLast(n); triangles.insertLast(n + 1); triangles.insertLast(n + 2);
            triangles.insertLast(n); triangles.insertLast(n + 2); triangles.insertLast(n + 3);
        }
        outline(c, finaleCorners, triangles);
    }

    // As the original gets its line: the shape in black a little out each way, then what is behind put back inside it.
    void outline(Canvas@ c, const array<Vec2> &in points, const array<uint> &in triangles)
    {
        if (triangles.length() == 0)
            return;
        const float line = 3;
        array<Vec2> moved;
        for (uint way = 0; way < 4; way++)
        {
            Vec2 move(way == 0 ? -line : way == 1 ? line : 0, way == 2 ? -line : way == 3 ? line : 0);
            blendPoints(moved, points, points, 0, Vec2(1, 1), move);
            c.mesh(null, moved, moved, Color(0, 0, 0), triangles);
        }
        places(moved, points);
        c.mesh(behindMap, points, moved, White, triangles);
    }

    // The picture's colours: 17 rows of 15 blocks. The data has a colour for each of 290 lines, the blocks of a row one
    // after another down it: the first row's among its 47 lines, the rest 16 lines to a row. The last row has only 3
    // lines, so takes the rest from the one above.
    void finaleBlocks(int tick)
    {
        for (int row = 0; row < 17; row++)
            for (int column = 0; column < 15; column++)
            {
                int line = (row == 0 ? 15 : 47 + 16 * (row - 1)) + column;
                if (line >= 290)
                    line -= 16;
                finaleColours.position = (tick * 290 + line) * 2;
                finaleCells[row * 15 + column] = amigaColours[finaleColours.readU16() & 4095];
            }
    }

    // Draws a grid's colours into its picture of where blocks meet: read between four blocks, a point is their mean.
    void map(Canvas@ c, Texture@ to, const array<Color> &in cells)
    {
        if (!c.beginPicture(blockMap, Color(0, 0, 0)))
            return;
        c.design(21, 17);
        c.quads(mapCorners, cellColours, cells);
        c.endPicture();
        if (!c.beginPicture(to, Color(0, 0, 0)))
            return;
        c.design(22, 18);
        array<Vec2> all = { Vec2(0, 0), Vec2(22, 0), Vec2(22, 18), Vec2(0, 18) };
        const float left = -0.5f / 21, right = 21.5f / 21, top = -0.5f / 17, bottom = 17.5f / 17;
        array<Vec2> uvs = { Vec2(left, top), Vec2(right, top), Vec2(right, bottom), Vec2(left, bottom) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        c.mesh(blockMap, all, uvs, White, two);
        c.endPicture();
    }

    // The picture over the screen, its points where the blocks' corners are.
    void stretch(Canvas@ c, Texture@ from)
    {
        const float wide = 960.0f / 15, high = 720.0f / 17;
        c.image(from, 160 - 3.5f * wide, -0.5f * high, 22 * wide, 18 * high);
    }

    // Where in a grid's picture each point of the screen looks.
    void places(array<Vec2> &inout found, const array<Vec2> &in points)
    {
        const float wide = 960.0f / 15, high = 720.0f / 17, across = 22 * wide, down = 18 * high;
        blendPoints(found, points, points, 0, Vec2(1 / across, 1 / down),
                    Vec2((3.5f * wide - 160) / across, 0.5f * high / down));
    }

    void drawLast(Canvas@ c)
    {
        int tick = (vblank - MIRROR_END) / 2;
        Texture@ shade = brownShades[((tick + 2) % 8) / 2];
        // At the end only the pattern is left, and its two colours pale to white in eleven steps.
        if (tick >= int(lasts.frames.length()))
        {
            int k = tick - int(lasts.frames.length()) + 1;
            c.rect(0, 0, 1280, 720, Color(0, 0, 0));
            // The pattern picture is 1 where the bit is clear and a half where it is set. The set colour is the
            // lighter of the two, so start above it and take the picture away.
            Color set = amiga(blend(0x502, 0xFFF, k, 11)), clear = amiga(blend(0x201, 0xFFF, k, 11));
            c.rect(0, 0, 1280, 720, Color(2 * set.r - clear.r, 2 * set.g - clear.g, 2 * set.b - clear.b));
            c.blend = BlendSubtract;
            spread(c, shade, Color(2 * (set.r - clear.r), 2 * (set.g - clear.g), 2 * (set.b - clear.b)));
            c.blend = BlendAlpha;
            return;
        }
        if (tick != lastShown)
        {
            lasts.decode(tick, lastCorners, lastMasks);
            lastShown = tick;
        }
        array<uint> palette(32);
        for (uint i = 0; i < 32; i++)
            palette[i] = lastColours[32 * lastFlags[tick] + i];
        halfBrite(c, lastCorners, lastMasks, palette, shade);
    }

    void drawMirror(Canvas@ c)
    {
        int since = vblank - FIRE_END;
        int tick = since / 2;
        if (tick >= int(mirrors.frames.length()))
            tick = mirrors.frames.length() - 1;
        if (tick != mirrorShown)
        {
            mirrors.decode(tick, mirrorCorners, mirrorMasks);
            // The cube was cut off at the sides of a 4:3 picture: stretched, it fills the whole screen.
            for (uint i = 0; i < mirrorCorners.length(); i++)
                mirrorCorners[i].x = (mirrorCorners[i].x - 165) * 1280 / 944;   // its edges are just inside 160..1120
            mirrorShown = tick;
        }
        // White from black, then into the first colours; later by way of white into the second and the third.
        array<uint> palette(16);
        int v = since + 1;
        for (uint i = 0; i < 16; i++)
        {
            uint one = mirrorColours[i], two = mirrorColours[16 + i], three = mirrorColours[32 + i];
            palette[i] = v <= 10 ? blend(0x000, 0xFFF, v - 1, 10) : v <= 21 ? blend(0xFFF, one, v - 11, 10)
                       : v < 281 ? one : v <= 291 ? blend(one, 0xFFF, v - 281, 10)
                       : v <= 301 ? blend(0xFFF, two, v - 292, 9) : v < 548 ? two
                       : v <= 558 ? blend(two, 0xFFF, v - 548, 10)
                       : v <= 568 ? blend(0xFFF, three, v - 559, 9) : three;
        }
        c.rect(0, 0, 1280, 720, Color(0, 0, 0));
        c.rect(0, 0, 1280, 720, amiga(palette[0]));
        // The bitplanes are switched on at the third picture.
        if (tick >= 2)
            fill(c, mirrorCorners, mirrorMasks, palette, 0);
    }

    // `k` of `of` steps from one Amiga colour to another.
    uint blend(uint from, uint to, int k, int of)
    {
        uint colour = 0;
        for (uint shift = 0; shift <= 8; shift += 4)
        {
            int a = (from >> shift) & 15, b = (to >> shift) & 15;
            colour |= uint(a + (b - a) * (k > of ? of : k) / of) << shift;
        }
        return colour;
    }

    void drawFire(Canvas@ c)
    {
        int since = vblank - BROWN_END;
        int tick = since / 2;
        if (tick >= int(fires.frames.length()))
            tick = fires.frames.length() - 1;
        if (tick != fireShown)
        {
            fires.decode(tick, fireCorners, fireMasks);
            fireShown = tick;
        }
        uint flags = fireFlags[tick];
        array<uint> palette = fireColours;
        if ((flags & 1) != 0)
            for (uint i = 1; i < 32; i++)
                palette[i] = palette[i] ^ 0xFFF;
        if ((flags & 4) != 0)
            palette[0] = (flags & 2) != 0 ? 0x104 : 0x500;
        // In its last vblanks the original counts the background down, a red step at a time.
        if (since >= 1608)
            palette[0] = (palette[0] + 0x1000 - 0x100 * ((since - 1606) / 2)) & 0xFFF;
        // The pattern moves on with each picture drawn, from the fourth.
        int moved = tick >= 3 ? tick - 2 : 0;
        halfBrite(c, fireCorners, fireMasks, palette, brownShades[((moved + 1) % 8) / 2]);
    }

    void drawBrown(Canvas@ c)
    {
        int tick = (vblank - BLUE_END) / 2;
        if (tick >= int(browns.frames.length()))
            tick = browns.frames.length() - 1;
        if (tick != brownShown)
        {
            browns.decode(tick, brownCorners, brownMasks);
            brownShown = tick;
        }
        halfBrite(c, brownCorners, brownMasks, brownColours, brownShades[((tick + 2) % 8) / 2]);
    }

    // The shapes in their colours, then the pattern: the sixth bitplane, where the Amiga halves the brightness.
    void halfBrite(Canvas@ c, const array<Vec2> &in points, const array<uint> &in which,
                   const array<uint> &in palette, Texture@ shade)
    {
        c.rect(0, 0, 1280, 720, amiga(palette[0]));
        if (modern)
            halo(c, seen(points, which, palette), Color(0, 0, 0), 0.35f);
        fill(c, points, which, palette, 0);
        c.blend = BlendMultiply;
        spread(c, shade, White);
        c.blend = BlendAlpha;
    }

    // A background pattern over the whole screen.
    void spread(Canvas@ c, Texture@ texture, const Color &in tint)
    {
        array<Vec2> points = { Vec2(0, 0), Vec2(1280, 0), Vec2(1280, 720), Vec2(0, 720) };
        array<Vec2> uvs = { Vec2(0, 0), Vec2(1, 0), Vec2(1, 1), Vec2(0, 1) };
        array<uint> two = { 0, 1, 2, 0, 2, 3 };
        c.mesh(texture, points, uvs, tint, two);
    }

    void drawBrite(Canvas@ c)
    {
        int tick = (vblank - GRID_END) / 2;
        if (tick >= int(brites.frames.length()))
            tick = brites.frames.length() - 1;
        if (tick != briteShown)
        {
            brites.decode(tick, briteCorners, briteMasks);
            briteShown = tick;
        }
        halfBrite(c, briteCorners, briteMasks, briteColours, shades[((tick + 2) % 8) / 2]);
    }
}
