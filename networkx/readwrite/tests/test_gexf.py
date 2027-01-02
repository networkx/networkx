import io
import time

import pytest

import networkx as nx


def test_gexf_v1_3(tmp_path):
    """'Basic graph' example from https://gexf.net/schema.html"""
    # GEXF file from published example
    data = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://gexf.net/1.3" version="1.3">
    <graph mode="static" defaultedgetype="directed">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge source="0" target="1" />
        </edges>
    </graph>
</gexf>
"""
    with open(fname := (tmp_path / "basic.gexf"), "w") as fh:
        fh.write(data)

    # Expected output based on xml input
    expected = nx.DiGraph([("0", "1")])
    nx.set_node_attributes(expected, {"0": "Hello", "1": "Word"}, name="label")
    expected.graph = {"mode": "static", "edge_default": {}}

    # Load example with version explicitly set
    G = nx.read_gexf(fname, version="1.3")
    assert nx.utils.graphs_equal(G, expected)

    # And with the "default" version
    G = nx.read_gexf(fname)
    assert nx.utils.graphs_equal(G, expected)


@pytest.mark.parametrize("time_attr", ("start", "end"))
@pytest.mark.parametrize("dyn_attr", ("static", "dynamic"))
def test_dynamic_graph_has_timeformat(time_attr, dyn_attr, tmp_path):
    """Ensure that graphs which have a 'start' or 'stop' attribute get a
    'timeformat' attribute upon parsing. See gh-7914."""
    G = nx.MultiGraph(mode=dyn_attr)
    G.add_node(0)
    G.nodes[0][time_attr] = 1
    # Write out
    fname = tmp_path / "foo.gexf"
    nx.write_gexf(G, fname)
    # Check that timeformat is added to saved data
    with open(fname) as fh:
        assert 'timeformat="long"' in fh.read()
    # Round-trip
    H = nx.read_gexf(fname)
    # If any node has a "start" or "end" attr, it is considered dynamic
    # regardless of the graph "mode" attr
    assert H.graph["mode"] == "dynamic"
    assert nx.utils.nodes_equal(G.edges, H.edges)


def test_dynamic_boolean_attvalue_is_lowercase(tmp_path):
    """Boolean values in dynamic (spelled) attributes must be written as the
    xsd:boolean literals 'true'/'false', matching the static path. Previously
    the dynamic branch wrote Python's 'True'/'False'."""
    G = nx.Graph(mode="dynamic")
    G.add_node("n", flag=[(True, 0, 1), (False, 1, 2)])
    fname = tmp_path / "bool.gexf"
    nx.write_gexf(G, fname)
    text = fname.read_text()
    assert 'value="true"' in text
    assert 'value="false"' in text
    assert 'value="True"' not in text
    assert 'value="False"' not in text
    # Values still round-trip to Python bools
    H = nx.read_gexf(fname)
    assert H.nodes["n"]["flag"] == [(True, 0, 1), (False, 1, 2)]


class TestGEXF:
    @classmethod
    def setup_class(cls):
        cls.simple_directed_data = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version="1.2">
    <graph mode="static" defaultedgetype="directed">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1" />
        </edges>
    </graph>
</gexf>
"""
        cls.simple_directed_graph = nx.DiGraph()
        cls.simple_directed_graph.add_node("0", label="Hello")
        cls.simple_directed_graph.add_node("1", label="World")
        cls.simple_directed_graph.add_edge("0", "1", id="0")

        cls.simple_directed_fh = io.BytesIO(cls.simple_directed_data.encode("UTF-8"))

        cls.attribute_data = """<?xml version="1.0" encoding="UTF-8"?>\
<gexf xmlns="http://www.gexf.net/1.2draft" xmlns:xsi="http://www.w3.\
org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.gexf.net/\
1.2draft http://www.gexf.net/1.2draft/gexf.xsd" version="1.2">
  <meta lastmodifieddate="2009-03-20">
    <creator>Gephi.org</creator>
    <description>A Web network</description>
  </meta>
  <graph defaultedgetype="directed">
    <attributes class="node">
      <attribute id="0" title="url" type="string"/>
      <attribute id="1" title="indegree" type="integer"/>
      <attribute id="2" title="frog" type="boolean">
        <default>true</default>
      </attribute>
    </attributes>
    <nodes>
      <node id="0" label="Gephi">
        <attvalues>
          <attvalue for="0" value="https://gephi.org"/>
          <attvalue for="1" value="1"/>
          <attvalue for="2" value="false"/>
        </attvalues>
      </node>
      <node id="1" label="Webatlas">
        <attvalues>
          <attvalue for="0" value="http://webatlas.fr"/>
          <attvalue for="1" value="2"/>
          <attvalue for="2" value="false"/>
        </attvalues>
      </node>
      <node id="2" label="RTGI">
        <attvalues>
          <attvalue for="0" value="http://rtgi.fr"/>
          <attvalue for="1" value="1"/>
          <attvalue for="2" value="true"/>
        </attvalues>
      </node>
      <node id="3" label="BarabasiLab">
        <attvalues>
          <attvalue for="0" value="http://barabasilab.com"/>
          <attvalue for="1" value="1"/>
          <attvalue for="2" value="true"/>
        </attvalues>
      </node>
    </nodes>
    <edges>
      <edge id="0" source="0" target="1" label="foo"/>
      <edge id="1" source="0" target="2"/>
      <edge id="2" source="1" target="0"/>
      <edge id="3" source="2" target="1"/>
      <edge id="4" source="0" target="3"/>
    </edges>
  </graph>
</gexf>
"""
        cls.attribute_graph = nx.DiGraph()
        cls.attribute_graph.graph["node_default"] = {"frog": True}
        cls.attribute_graph.graph["description"] = "A Web network"
        cls.attribute_graph.add_node(
            "0", label="Gephi", url="https://gephi.org", indegree=1, frog=False
        )
        cls.attribute_graph.add_node(
            "1", label="Webatlas", url="http://webatlas.fr", indegree=2, frog=False
        )
        cls.attribute_graph.add_node(
            "2", label="RTGI", url="http://rtgi.fr", indegree=1, frog=True
        )
        cls.attribute_graph.add_node(
            "3",
            label="BarabasiLab",
            url="http://barabasilab.com",
            indegree=1,
            frog=True,
        )
        cls.attribute_graph.add_edge("0", "1", id="0", label="foo")
        cls.attribute_graph.add_edge("0", "2", id="1")
        cls.attribute_graph.add_edge("1", "0", id="2")
        cls.attribute_graph.add_edge("2", "1", id="3")
        cls.attribute_graph.add_edge("0", "3", id="4")
        cls.attribute_fh = io.BytesIO(cls.attribute_data.encode("UTF-8"))

        cls.simple_undirected_data = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version="1.2">
    <graph mode="static" defaultedgetype="undirected">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1" />
        </edges>
    </graph>
</gexf>
"""
        cls.simple_undirected_graph = nx.Graph()
        cls.simple_undirected_graph.add_node("0", label="Hello")
        cls.simple_undirected_graph.add_node("1", label="World")
        cls.simple_undirected_graph.add_edge("0", "1", id="0")

        cls.simple_undirected_fh = io.BytesIO(
            cls.simple_undirected_data.encode("UTF-8")
        )

    def test_read_simple_directed_graphml(self):
        G = self.simple_directed_graph
        H = nx.read_gexf(self.simple_directed_fh)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(G.edges()) == sorted(H.edges())
        assert sorted(G.edges(data=True)) == sorted(H.edges(data=True))
        self.simple_directed_fh.seek(0)

    def test_write_read_simple_directed_graphml(self):
        G = self.simple_directed_graph
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(G.edges()) == sorted(H.edges())
        assert sorted(G.edges(data=True)) == sorted(H.edges(data=True))
        self.simple_directed_fh.seek(0)

    def test_read_simple_undirected_graphml(self):
        G = self.simple_undirected_graph
        H = nx.read_gexf(self.simple_undirected_fh)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )
        self.simple_undirected_fh.seek(0)

    def test_read_attribute_graphml(self):
        G = self.attribute_graph
        H = nx.read_gexf(self.attribute_fh)
        assert sorted(G.nodes(True)) == sorted(H.nodes(data=True))
        assert H.graph.get("description") == "A Web network"
        ge = sorted(G.edges(data=True))
        he = sorted(H.edges(data=True))
        for a, b in zip(ge, he):
            assert a == b
        self.attribute_fh.seek(0)

    def test_directed_edge_in_undirected(self):
        s = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version='1.2'>
    <graph mode="static" defaultedgetype="undirected" name="">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1" type="directed"/>
        </edges>
    </graph>
</gexf>
"""
        fh = io.BytesIO(s.encode("UTF-8"))
        pytest.raises(nx.NetworkXError, nx.read_gexf, fh)

    def test_undirected_edge_in_directed(self):
        s = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version='1.2'>
    <graph mode="static" defaultedgetype="directed" name="">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1" type="undirected"/>
        </edges>
    </graph>
</gexf>
"""
        fh = io.BytesIO(s.encode("UTF-8"))
        pytest.raises(nx.NetworkXError, nx.read_gexf, fh)

    def test_key_raises(self):
        s = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version='1.2'>
    <graph mode="static" defaultedgetype="directed" name="">
        <nodes>
            <node id="0" label="Hello">
              <attvalues>
                <attvalue for='0' value='1'/>
              </attvalues>
            </node>
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1" type="undirected"/>
        </edges>
    </graph>
</gexf>
"""
        fh = io.BytesIO(s.encode("UTF-8"))
        pytest.raises(nx.NetworkXError, nx.read_gexf, fh)

    @pytest.mark.parametrize(
        "attributes_tag", ['<attributes class="graph">', "<attributes>"]
    )
    def test_unknown_attribute_class_raises(self, attributes_tag):
        s = f"""<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version='1.2'>
    <graph mode="static" defaultedgetype="directed" name="">
        {attributes_tag}
            <attribute id="0" title="url" type="string"/>
        </attributes>
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1"/>
        </edges>
    </graph>
</gexf>
"""
        fh = io.BytesIO(s.encode("UTF-8"))
        pytest.raises(nx.NetworkXError, nx.read_gexf, fh)

    def test_relabel(self):
        s = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://www.gexf.net/1.2draft" version='1.2'>
    <graph mode="static" defaultedgetype="directed" name="">
        <nodes>
            <node id="0" label="Hello" />
            <node id="1" label="Word" />
        </nodes>
        <edges>
            <edge id="0" source="0" target="1"/>
        </edges>
    </graph>
</gexf>
"""
        fh = io.BytesIO(s.encode("UTF-8"))
        G = nx.read_gexf(fh, relabel=True)
        assert sorted(G.nodes()) == ["Hello", "Word"]

    def test_default_attribute(self):
        G = nx.Graph()
        G.add_node(1, label="1", color="green")
        nx.add_path(G, [0, 1, 2, 3])
        G.add_edge(1, 2, foo=3)
        G.graph["node_default"] = {"color": "yellow"}
        G.graph["edge_default"] = {"foo": 7}
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )
        # Reading a gexf graph always sets mode attribute to either
        # 'static' or 'dynamic'. Remove the mode attribute from the
        # read graph for the sake of comparing remaining attributes.
        del H.graph["mode"]
        assert G.graph == H.graph

    def test_serialize_ints_to_strings(self):
        G = nx.Graph()
        G.add_node(1, id=7, label=77)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert list(H) == [7]
        assert H.nodes[7]["label"] == "77"

    def test_write_with_node_attributes(self):
        # Addresses #673.
        G = nx.Graph()
        G.add_edges_from([(0, 1), (1, 2), (2, 3)])
        for i in range(4):
            G.nodes[i]["id"] = i
            G.nodes[i]["label"] = i
            G.nodes[i]["pid"] = i
            G.nodes[i]["start"] = i
            G.nodes[i]["end"] = i + 1

        expected = f"""<gexf xmlns="http://www.gexf.net/1.2draft" xmlns:xsi\
="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation=\
"http://www.gexf.net/1.2draft http://www.gexf.net/1.2draft/\
gexf.xsd" version="1.2">
  <meta lastmodifieddate="{time.strftime("%Y-%m-%d")}">
    <creator>NetworkX {nx.__version__}</creator>
  </meta>
  <graph defaultedgetype="undirected" mode="dynamic" name="" timeformat="long">
    <nodes>
      <node id="0" label="0" pid="0" start="0" end="1" />
      <node id="1" label="1" pid="1" start="1" end="2" />
      <node id="2" label="2" pid="2" start="2" end="3" />
      <node id="3" label="3" pid="3" start="3" end="4" />
    </nodes>
    <edges>
      <edge source="0" target="1" id="0" />
      <edge source="1" target="2" id="1" />
      <edge source="2" target="3" id="2" />
    </edges>
  </graph>
</gexf>"""
        obtained = "\n".join(nx.generate_gexf(G))
        assert expected == obtained

    def test_edge_id_construct(self):
        G = nx.Graph()
        G.add_edges_from([(0, 1, {"id": 0}), (1, 2, {"id": 2}), (2, 3)])

        expected = f"""<gexf xmlns="http://www.gexf.net/1.2draft" xmlns:xsi\
="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.\
gexf.net/1.2draft http://www.gexf.net/1.2draft/gexf.xsd" version="1.2">
  <meta lastmodifieddate="{time.strftime("%Y-%m-%d")}">
    <creator>NetworkX {nx.__version__}</creator>
  </meta>
  <graph defaultedgetype="undirected" mode="static" name="">
    <nodes>
      <node id="0" label="0" />
      <node id="1" label="1" />
      <node id="2" label="2" />
      <node id="3" label="3" />
    </nodes>
    <edges>
      <edge source="0" target="1" id="0" />
      <edge source="1" target="2" id="2" />
      <edge source="2" target="3" id="1" />
    </edges>
  </graph>
</gexf>"""

        obtained = "\n".join(nx.generate_gexf(G))
        assert expected == obtained

    def test_numpy_type(self):
        np = pytest.importorskip("numpy")
        G = nx.path_graph(4)
        nx.set_node_attributes(G, {n: n for n in np.arange(4)}, "number")
        G[0][1]["edge-number"] = np.float64(1.1)

        expected = f"""<gexf xmlns="http://www.gexf.net/1.2draft"\
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation\
="http://www.gexf.net/1.2draft http://www.gexf.net/1.2draft/gexf.xsd"\
 version="1.2">
  <meta lastmodifieddate="{time.strftime("%Y-%m-%d")}">
    <creator>NetworkX {nx.__version__}</creator>
  </meta>
  <graph defaultedgetype="undirected" mode="static" name="">
    <attributes mode="static" class="edge">
      <attribute id="1" title="edge-number" type="float" />
    </attributes>
    <attributes mode="static" class="node">
      <attribute id="0" title="number" type="int" />
    </attributes>
    <nodes>
      <node id="0" label="0">
        <attvalues>
          <attvalue for="0" value="0" />
        </attvalues>
      </node>
      <node id="1" label="1">
        <attvalues>
          <attvalue for="0" value="1" />
        </attvalues>
      </node>
      <node id="2" label="2">
        <attvalues>
          <attvalue for="0" value="2" />
        </attvalues>
      </node>
      <node id="3" label="3">
        <attvalues>
          <attvalue for="0" value="3" />
        </attvalues>
      </node>
    </nodes>
    <edges>
      <edge source="0" target="1" id="0">
        <attvalues>
          <attvalue for="1" value="1.1" />
        </attvalues>
      </edge>
      <edge source="1" target="2" id="1" />
      <edge source="2" target="3" id="2" />
    </edges>
  </graph>
</gexf>"""
        obtained = "\n".join(nx.generate_gexf(G))
        assert expected == obtained

    def test_bool(self):
        G = nx.Graph()
        G.add_node(1, testattr=True)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert H.nodes[1]["testattr"]

    # Test for NaN, INF and -INF
    def test_specials(self):
        from math import isnan

        inf, nan = float("inf"), float("nan")
        G = nx.Graph()
        G.add_node(1, testattr=inf, strdata="inf", key="a")
        G.add_node(2, testattr=nan, strdata="nan", key="b")
        G.add_node(3, testattr=-inf, strdata="-inf", key="c")

        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        filetext = fh.read()
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)

        assert b"INF" in filetext
        assert b"NaN" in filetext
        assert b"-INF" in filetext

        assert H.nodes[1]["testattr"] == inf
        assert isnan(H.nodes[2]["testattr"])
        assert H.nodes[3]["testattr"] == -inf

        assert H.nodes[1]["strdata"] == "inf"
        assert H.nodes[2]["strdata"] == "nan"
        assert H.nodes[3]["strdata"] == "-inf"

        assert H.nodes[1]["networkx_key"] == "a"
        assert H.nodes[2]["networkx_key"] == "b"
        assert H.nodes[3]["networkx_key"] == "c"

    def test_simple_list(self):
        G = nx.Graph()
        list_value = [(1, 2, 3), (9, 1, 2)]
        G.add_node(1, key=list_value)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert H.nodes[1]["networkx_key"] == list_value

    def test_dynamic_mode(self):
        G = nx.Graph()
        G.add_node(1, label="1", color="green")
        G.graph["mode"] = "dynamic"
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

    def test_multigraph_with_missing_attributes(self):
        G = nx.MultiGraph()
        G.add_node(0, label="1", color="green")
        G.add_node(1, label="2", color="green")
        G.add_edge(0, 1, id="0", weight=3, type="undirected", start=0, end=1)
        G.add_edge(0, 1, id="1", label="foo", start=0, end=1)
        G.add_edge(0, 1)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

    def test_missing_viz_attributes(self):
        G = nx.Graph()
        G.add_node(0, label="1", color="green")
        G.nodes[0]["viz"] = {"size": 54}
        G.nodes[0]["viz"]["position"] = {"x": 0, "y": 1, "z": 0}
        G.nodes[0]["viz"]["color"] = {"r": 0, "g": 0, "b": 256}
        G.nodes[0]["viz"]["shape"] = "http://random.url"
        G.nodes[0]["viz"]["thickness"] = 2
        fh = io.BytesIO()
        nx.write_gexf(G, fh, version="1.1draft")
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

        # Test missing alpha value for version >draft1.1 - set default alpha value
        # to 1.0 instead of `None` when writing for better general compatibility
        fh = io.BytesIO()
        # G.nodes[0]["viz"]["color"] does not have an alpha value explicitly defined
        # so the default is used instead
        nx.write_gexf(G, fh, version="1.2draft")
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert H.nodes[0]["viz"]["color"]["a"] == 1.0

        # Second graph for the other branch
        G = nx.Graph()
        G.add_node(0, label="1", color="green")
        G.nodes[0]["viz"] = {"size": 54}
        G.nodes[0]["viz"]["position"] = {"x": 0, "y": 1, "z": 0}
        G.nodes[0]["viz"]["color"] = {"r": 0, "g": 0, "b": 256, "a": 0.5}
        G.nodes[0]["viz"]["shape"] = "ftp://random.url"
        G.nodes[0]["viz"]["thickness"] = 2
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

    def test_slice_and_spell(self):
        # Test spell first, so version = 1.2
        G = nx.Graph()
        G.add_node(0, label="1", color="green")
        G.nodes[0]["spells"] = [(1, 2)]
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

        G = nx.Graph()
        G.add_node(0, label="1", color="green")
        G.nodes[0]["slices"] = [(1, 2)]
        fh = io.BytesIO()
        nx.write_gexf(G, fh, version="1.1draft")
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

    def test_add_parent(self):
        G = nx.Graph()
        G.add_node(0, label="1", color="green", parents=[1, 2])
        fh = io.BytesIO()
        nx.write_gexf(G, fh)
        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(sorted(e) for e in G.edges()) == sorted(
            sorted(e) for e in H.edges()
        )

    def test_round_trip_mixed_type_float_to_string(self):
        G = nx.Graph()
        G.add_node(1, bar=1.234)
        G.add_node(2, bar="stringval")
        fh = io.BytesIO()
        # Assert write_gexf throws error when trying to write a graph with mixed types for the same attribute
        with pytest.raises(
            ValueError,
            match="Attribute bar has type double but value string was given.",
        ):
            nx.write_gexf(G, fh)

    def test_round_trip_mixed_type_int_to_string(self):
        G = nx.Graph()
        G.add_node(1, bar=1)
        G.add_node(2, bar="stringval")
        fh = io.BytesIO()
        # Assert write_gexf throws error when trying to write a graph with mixed types for the same attribute
        with pytest.raises(
            ValueError,
            match="Attribute bar has type long but value string was given.",
        ):
            nx.write_gexf(G, fh)

    def test_type_promotion_integer_to_integer(self):
        G = nx.Graph()
        G.add_node(1, foo=1)
        G.add_node(2, foo=2)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)

        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert isinstance(H.nodes[1].get("foo"), int)
        assert G.nodes[1].get("foo") == H.nodes[1].get("foo")
        assert isinstance(H.nodes[2].get("foo"), int)
        assert G.nodes[2].get("foo") == H.nodes[2].get("foo")

    def test_type_promotion_float_to_float(self):
        G = nx.Graph()
        G.add_node(1, baz=1.1)
        G.add_node(2, baz=2.3)
        fh = io.BytesIO()
        nx.write_gexf(G, fh)

        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert isinstance(H.nodes[1].get("baz"), float)
        assert G.nodes[1].get("baz") == H.nodes[1].get("baz")
        assert isinstance(H.nodes[2].get("baz"), float)
        assert G.nodes[2].get("baz") == H.nodes[2].get("baz")

    def test_meta_description_keywords_round_trip(self):
        G = nx.DiGraph()
        G.add_node(0, label="Node0")
        G.add_edge(0, 1)
        G.graph["description"] = "Test description"
        G.graph["keywords"] = "test, network, graph"
        fh = io.BytesIO()
        nx.write_gexf(G, fh)

        fh.seek(0)
        H = nx.read_gexf(fh, node_type=int)
        assert H.graph.get("description") == "Test description"
        assert H.graph.get("keywords") == "test, network, graph"
        assert sorted(G.nodes()) == sorted(H.nodes())
        assert sorted(G.edges()) == sorted(H.edges())


@pytest.mark.parametrize("version", ("1.1draft", "1.2draft"))
def test_static_list_attributes_legacy_versions(version):
    """Non-dynamic list attributes should serialize as static strings in <1.3
    instead of failing to unpack as (value, start, end) triples. See gh-5597."""
    G = nx.Graph()
    G.add_node(
        0,
        floats=[0.1, 0.2, 0.3, 0.4],
        two_ints=[1, 2],
        empty=[],
        three_char_strs=["abc", "def"],
        nested=[[1, 2], [3, 4]],
    )
    G.add_edge(0, 1, weights=[1.0, 2.0])

    fh = io.BytesIO()
    nx.write_gexf(G, fh, version=version)
    fh.seek(0)
    H = nx.read_gexf(fh, node_type=int, version=version)

    assert H.graph["mode"] == "static"
    assert H.nodes[0]["floats"] == "[0.1, 0.2, 0.3, 0.4]"
    assert H.nodes[0]["two_ints"] == "[1, 2]"
    assert H.nodes[0]["empty"] == "[]"
    assert H.nodes[0]["three_char_strs"] == "['abc', 'def']"
    assert H.nodes[0]["nested"] == "[[1, 2], [3, 4]]"
    assert H.edges[0, 1]["weights"] == "[1.0, 2.0]"


def test_mixed_dynamic_and_static_attributes_same_node():
    """A dynamic attribute on a node must not leak mode='dynamic' to a
    following static attribute on the same node."""
    G = nx.Graph()
    G.add_node(0, dyn=[(10, 1, 2), (20, 2, 3)], tags=["ml", "graph"])

    fh = io.BytesIO()
    nx.write_gexf(G, fh, version="1.3")
    fh.seek(0)
    H = nx.read_gexf(fh, node_type=int)

    assert H.graph["mode"] == "dynamic"
    assert H.nodes[0]["dyn"] == [(10, 1, 2), (20, 2, 3)]
    assert H.nodes[0]["tags"] == ["ml", "graph"]


def test_gexf_v1_3_list_attributes_round_trip():
    """GEXF 1.3 typed list attributes round-trip to typed Python lists."""
    from math import isnan

    G = nx.DiGraph()
    G.graph["node_default"] = {"tags": ["default_a", "default_b"]}
    G.graph["edge_default"] = {"scores": [0, 1]}
    G.add_node(
        0,
        ints=[1, -2, 3],
        floats=[1.5, -0.25, float("inf"), float("-inf"), float("nan")],
        bools=[True, False, True],
        tags=["foo", "bar"],
        tricky_strs=["hello, world", "it's", "", " [x] ", 'a"b', "c\\d"],
        empty_all=[],
        empty_first=[],
        empty_second=[10, 20],
    )
    G.add_node(
        1,
        empty_all=[],
        empty_first=[30, 40],
        empty_second=[],
    )
    G.add_edge(0, 1, scores=[100, 200], flags=[False, True])

    xml_text = "\n".join(nx.generate_gexf(G, version="1.3"))
    assert 'type="listlong"' in xml_text
    assert 'type="listdouble"' in xml_text
    assert 'type="listboolean"' in xml_text
    assert 'type="liststring"' in xml_text
    assert 'value="[true, false, true]"' in xml_text
    assert 'value="[foo, bar]"' in xml_text

    fh = io.BytesIO(xml_text.encode("utf-8"))
    H = nx.read_gexf(fh, node_type=int)

    assert H.nodes[0]["ints"] == [1, -2, 3]
    assert H.nodes[0]["floats"][:4] == [1.5, -0.25, float("inf"), float("-inf")]
    assert isnan(H.nodes[0]["floats"][4])
    assert H.nodes[0]["bools"] == [True, False, True]
    assert H.nodes[0]["tags"] == ["foo", "bar"]
    assert H.nodes[0]["tricky_strs"] == [
        "hello, world",
        "it's",
        "",
        " [x] ",
        'a"b',
        "c\\d",
    ]
    assert H.nodes[0]["empty_all"] == []
    assert H.nodes[1]["empty_all"] == []
    assert H.nodes[0]["empty_first"] == []
    assert H.nodes[1]["empty_first"] == [30, 40]
    assert H.nodes[0]["empty_second"] == [10, 20]
    assert H.nodes[1]["empty_second"] == []
    assert H.edges[0, 1]["scores"] == [100, 200]
    assert H.edges[0, 1]["flags"] == [False, True]
    assert H.graph["node_default"] == {"tags": ["default_a", "default_b"]}
    assert H.graph["edge_default"] == {"scores": [0, 1]}


def test_gexf_v1_3_primer_list_types_read():
    """Read GEXF 1.3 list types formatted per the GEXF 1.3 Primer & XSD."""
    data = """<?xml version="1.0" encoding="UTF-8"?>
<gexf xmlns="http://gexf.net/1.3" version="1.3">
  <graph mode="static" defaultedgetype="directed">
    <attributes class="node">
      <attribute id="0" title="hobby" type="liststring">
        <default>[ski, dance]</default>
      </attribute>
      <attribute id="1" title="quoted" type="liststring"/>
      <attribute id="2" title="counts" type="listinteger"/>
      <attribute id="3" title="shorts" type="listshort"/>
      <attribute id="4" title="bytes" type="listbyte"/>
      <attribute id="5" title="bigints" type="listbiginteger"/>
      <attribute id="6" title="floats" type="listfloat"/>
      <attribute id="7" title="decimals" type="listbigdecimal"/>
      <attribute id="8" title="chars" type="listchar"/>
      <attribute id="9" title="flags" type="listboolean"/>
    </attributes>
    <nodes>
      <node id="0" label="A">
        <attvalues>
          <attvalue for="0" value="[foo3, foo2]"/>
          <attvalue for="1" value="['foo, 1', &quot;bar, 2&quot;]"/>
          <attvalue for="2" value="[1, 2, 3]"/>
          <attvalue for="3" value="[4, 5]"/>
          <attvalue for="4" value="[6, 7]"/>
          <attvalue for="5" value="[1000000000000]"/>
          <attvalue for="6" value="[1.25, 2.5]"/>
          <attvalue for="7" value="[3.75]"/>
          <attvalue for="8" value="[a, b]"/>
          <attvalue for="9" value="[true, false]"/>
        </attvalues>
      </node>
      <node id="1" label="B">
        <attvalues>
          <attvalue for="0" value=""/>
          <attvalue for="2" value="[]"/>
        </attvalues>
      </node>
    </nodes>
    <edges/>
  </graph>
</gexf>
"""
    G = nx.read_gexf(io.BytesIO(data.encode("utf-8")))
    assert G.graph["node_default"]["hobby"] == ["ski", "dance"]
    assert G.nodes["0"]["hobby"] == ["foo3", "foo2"]
    assert G.nodes["0"]["quoted"] == ["foo, 1", "bar, 2"]
    assert G.nodes["0"]["counts"] == [1, 2, 3]
    assert G.nodes["0"]["shorts"] == [4, 5]
    assert G.nodes["0"]["bytes"] == [6, 7]
    assert G.nodes["0"]["bigints"] == [1000000000000]
    assert G.nodes["0"]["floats"] == [1.25, 2.5]
    assert G.nodes["0"]["decimals"] == [3.75]
    assert G.nodes["0"]["chars"] == ["a", "b"]
    assert G.nodes["0"]["flags"] == [True, False]
    assert G.nodes["1"]["hobby"] == []
    assert G.nodes["1"]["counts"] == []


def test_gexf_v1_3_list_validation_errors():
    """Mixed or unsupported list element types raise ValueError / TypeError in v1.3."""
    # Mixed types within one list
    G = nx.Graph()
    G.add_node(0, bad=[1, "a"])
    with pytest.raises(ValueError, match="Attribute bad has type listlong"):
        nx.write_gexf(G, io.BytesIO(), version="1.3")

    # bool and int in same list should not silently coerce
    G = nx.Graph()
    G.add_node(0, bad=[True, 1])
    with pytest.raises(ValueError, match="Attribute bad has type listboolean"):
        nx.write_gexf(G, io.BytesIO(), version="1.3")

    # Mixed list types across nodes
    G = nx.Graph()
    G.add_node(0, items=[1, 2])
    G.add_node(1, items=["a", "b"])
    with pytest.raises(ValueError, match="Attribute items has type listlong"):
        nx.write_gexf(G, io.BytesIO(), version="1.3")

    # Scalar on one node and empty list on another node
    G = nx.Graph()
    G.add_node(0, items=42)
    G.add_node(1, items=[])
    with pytest.raises(ValueError, match="Attribute items has type long"):
        nx.write_gexf(G, io.BytesIO(), version="1.3")

    # Nested list or dict element in v1.3
    for bad_val in ([[1, 2]], [{"a": 1}]):
        G = nx.Graph()
        G.add_node(0, nested=bad_val)
        with pytest.raises(TypeError, match="attribute value type is not allowed"):
            nx.write_gexf(G, io.BytesIO(), version="1.3")


def test_gexf_v1_3_numpy_list_attributes():
    np = pytest.importorskip("numpy")
    G = nx.Graph()
    G.add_node(
        0, ints=[np.int64(1), np.int64(2)], floats=[np.float32(0.5), np.float32(1.5)]
    )

    fh = io.BytesIO()
    nx.write_gexf(G, fh, version="1.3")
    fh.seek(0)
    H = nx.read_gexf(fh, node_type=int)

    assert H.nodes[0]["ints"] == [1, 2]
    assert all(type(x) is int for x in H.nodes[0]["ints"])
    assert H.nodes[0]["floats"] == [0.5, 1.5]
    assert all(type(x) is float for x in H.nodes[0]["floats"])
