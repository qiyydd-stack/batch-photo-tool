from batch_photo_tool.widgets import DroppableListWidget


def test_droppable_list_widget_is_exposed_from_widgets_module():
    assert DroppableListWidget.__name__ == "DroppableListWidget"
