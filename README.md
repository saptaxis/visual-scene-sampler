# visual-scene-sampler

Synthetic visual scenes, each with a full annotation.

Every image comes with a JSON record of what is in it: each object's shape,
colour, size, position, bounding box and area as drawn. Scenes are made to a
specification ("seven shapes, four of them red"), and whatever the specification leaves open is sampled from a seed, so
any scene can be regenerated exactly. A sampler core turns this into balanced,
reproducible image sets, or into an endless stream for a search or a training
loop.

It knows nothing about questions or models. Images come out as Pillow images and PNGs,
records as JSON; turning them into questions, answers and model inputs is left
to the code that uses them.

Shapes for now. Other kinds of scene may follow.

**Status:** nothing built yet. Early research code, private for now.
