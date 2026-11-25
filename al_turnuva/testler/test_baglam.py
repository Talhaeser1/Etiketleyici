import torch

from al_turnuva.baglam import tutulan_olasiliklar


def test_nms_sonrasi_kutu_ham_aday_olasiligini_korur():
    # xywh + iki sınıf skoru; yakın güvenler yanlış adaya bağlanmamalı.
    raw = torch.tensor([[[10., 100.], [10., 100.], [8., 8.], [8., 8.],
                         [.9, .89], [.1, .11]]])
    vectors = tutulan_olasiliklar(raw, conf=.05, iou=.7)
    assert [round(v[0], 2) for v in vectors] == [.9, .89]
    assert [round(v[1], 2) for v in vectors] == [.1, .11]
