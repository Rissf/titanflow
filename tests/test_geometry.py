"""Smoke tests for the conveyor graph model."""

import numpy as np
import pytest

from conveyor_graph import ConveyorLayout, Node


@pytest.fixture
def simple_layout() -> ConveyorLayout:
    """A minimal closed-loop conveyor: 3 carry + 3 return nodes."""
    return ConveyorLayout([
        Node(0, 0, 0, 0, ["tail"]),
        Node(100, 0, 5, 0),
        Node(200, 0, 10, 0, ["head"]),
        Node(200, 0, 8, 1),
        Node(100, 0, 3, 1),
        Node(0, 0, 0, 1, ["takeup"]),
    ])


class TestNode:
    def test_coords(self) -> None:
        n = Node(1.0, 2.0, 3.0)
        assert list(n.coords()) == [1.0, 2.0, 3.0]

    def test_default_strand(self) -> None:
        n = Node(0, 0, 0)
        assert n.strand == 0

    def test_tags(self) -> None:
        n = Node(0, 0, 0, tags=["tail", "feed"])
        assert n.tags == ["tail", "feed"]


class TestIncidenceMatrix:
    def test_shape(self, simple_layout: ConveyorLayout) -> None:
        B = simple_layout.incidence_matrix
        assert B.shape == (6, 6), "Closed loop: n_nodes == n_edges"

    def test_column_sums_zero(self, simple_layout: ConveyorLayout) -> None:
        """Each column has exactly one −1 and one +1."""
        assert np.allclose(simple_layout.incidence_matrix.sum(axis=0), 0)


class TestEdges:
    def test_count(self, simple_layout: ConveyorLayout) -> None:
        assert len(simple_layout.edge_lengths()) == 6

    def test_non_negative(self, simple_layout: ConveyorLayout) -> None:
        assert (simple_layout.edge_lengths() >= 0).all()

    def test_vectors_shape(self, simple_layout: ConveyorLayout) -> None:
        v = simple_layout.edge_vectors()
        assert v.shape == (6, 3)


class TestGraphMatrices:
    def test_adjacency_edges(self, simple_layout: ConveyorLayout) -> None:
        A = simple_layout.adjacency_matrix()
        assert A.sum() == 6  # 6 directed edges

    def test_laplacian_row_sum(self, simple_layout: ConveyorLayout) -> None:
        L = simple_layout.laplacian_matrix()
        assert np.allclose(L.sum(axis=1), 0)


class TestStrandHelpers:
    def test_carry_count(self, simple_layout: ConveyorLayout) -> None:
        assert len(simple_layout.carry_nodes()) == 3

    def test_return_count(self, simple_layout: ConveyorLayout) -> None:
        assert len(simple_layout.return_nodes()) == 3


class TestUnwrappedProfile:
    def test_shape(self, simple_layout: ConveyorLayout) -> None:
        profile = simple_layout.unwrapped_xz_profile()
        assert profile.shape[1] == 2
        assert profile.shape[0] == 7  # N+1 for closed loop

    def test_starts_at_zero(self, simple_layout: ConveyorLayout) -> None:
        profile = simple_layout.unwrapped_xz_profile()
        assert profile[0, 0] == 0.0


class TestNodeLinkExport:
    def test_structure(self, simple_layout: ConveyorLayout) -> None:
        nl = simple_layout.to_node_link()
        assert len(nl["nodes"]) == 6
        assert len(nl["links"]) == 6
        assert nl["directed"] is True

    def test_tags_preserved(self, simple_layout: ConveyorLayout) -> None:
        nl = simple_layout.to_node_link()
        assert "tail" in nl["nodes"][0]["tags"]
        assert "head" in nl["nodes"][2]["tags"]
