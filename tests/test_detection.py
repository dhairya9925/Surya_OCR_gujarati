def test_detection(detection_predictor, test_image):
    detection_results = detection_predictor([test_image])

    assert len(detection_results) == 1
    assert detection_results[0].image_bbox == [0, 0, 1024, 1024]

    bboxes = detection_results[0].bboxes
    assert len(bboxes) == 4


def test_detection_chunking(detection_predictor, test_image_tall):
    detection_results = detection_predictor([test_image_tall])

    assert len(detection_results) == 1
    assert detection_results[0].image_bbox == [0, 0, 4096, 4096]

    bboxes = detection_results[0].bboxes
    assert len(bboxes) >= 3 # Sometimes merges into 3
    assert abs(4000 - bboxes[1].polygon[0][0]) < 50


def test_short_line_margin_expansion_uses_small_line_rules():
    from surya.detection.heatmap import _compute_box_expand_margins
    from surya.settings import settings

    x_margin, y_margin = _compute_box_expand_margins(
        settings.DETECTOR_SMALL_LINE_HEIGHT_PX - 1,
        200,
    )

    assert x_margin == settings.DETECTOR_BOX_X_EXPAND_MARGIN
    assert y_margin == settings.DETECTOR_BOX_Y_EXPAND_MARGIN_SMALL_LINES


def test_tall_line_margin_expansion_uses_default_rules():
    from surya.detection.heatmap import _compute_box_expand_margins
    from surya.settings import settings

    x_margin, y_margin = _compute_box_expand_margins(
        settings.DETECTOR_SMALL_LINE_HEIGHT_PX + 1,
        200,
    )

    assert x_margin == settings.DETECTOR_BOX_X_EXPAND_MARGIN
    assert y_margin == settings.DETECTOR_BOX_Y_EXPAND_MARGIN
