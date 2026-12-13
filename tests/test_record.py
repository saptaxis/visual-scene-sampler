from visual_scene_sampler.record import Object, Scene


def test_scene_round_trips_through_json():
    scene = Scene(
        width=448,
        height=448,
        seed=7,
        spec={"count": 1},
        objects=[
            Object(id=0, shape="circle", colour="red", size=60,
                   centre=(100, 120), bbox=(70, 90, 130, 150), area_px=2827),
        ],
    )
    assert Scene.from_json(scene.to_json()) == scene
