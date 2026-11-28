from datetime import datetime, timezone
import json

from ..extensions import db


def _now():
    return datetime.now(timezone.utc)


class Network(db.Model):
    __tablename__ = "networks"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    junctions = db.relationship("Junction", back_populates="network", cascade="all, delete-orphan",
                                passive_deletes=True)
    roads = db.relationship("Road", back_populates="network", cascade="all, delete-orphan",
                            passive_deletes=True)
    solutions = db.relationship("Solution", back_populates="network", cascade="all, delete-orphan",
                                passive_deletes=True, order_by="Solution.created_at.desc()")


class Junction(db.Model):
    __tablename__ = "junctions"
    id = db.Column(db.Integer, primary_key=True)
    network_id = db.Column(db.Integer, db.ForeignKey("networks.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(60), nullable=False)
    position_x = db.Column(db.Float, default=0)
    position_y = db.Column(db.Float, default=0)
    network = db.relationship("Network", back_populates="junctions")


class Road(db.Model):
    __tablename__ = "roads"
    id = db.Column(db.Integer, primary_key=True)
    network_id = db.Column(db.Integer, db.ForeignKey("networks.id", ondelete="CASCADE"), nullable=False)
    # NULL endpoint = external boundary road (traffic entering / leaving the city)
    source_junction_id = db.Column(db.Integer, db.ForeignKey("junctions.id", ondelete="CASCADE"))
    destination_junction_id = db.Column(db.Integer, db.ForeignKey("junctions.id", ondelete="CASCADE"))
    road_name = db.Column(db.String(60), nullable=False)
    flow_value = db.Column(db.String(40))  # stored as text so decimals stay exact
    is_known = db.Column(db.Boolean, default=False, nullable=False)
    network = db.relationship("Network", back_populates="roads")
    observations = db.relationship("ObservedFlow", back_populates="road", cascade="all, delete-orphan",
                                   passive_deletes=True)


class ObservedFlow(db.Model):
    __tablename__ = "observed_flows"
    id = db.Column(db.Integer, primary_key=True)
    road_id = db.Column(db.Integer, db.ForeignKey("roads.id", ondelete="CASCADE"), nullable=False)
    observed_value = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime, default=_now)
    road = db.relationship("Road", back_populates="observations")


class Solution(db.Model):
    __tablename__ = "solutions"
    id = db.Column(db.Integer, primary_key=True)
    network_id = db.Column(db.Integer, db.ForeignKey("networks.id", ondelete="CASCADE"), nullable=False)
    coefficient_matrix = db.Column(db.Text)   # JSON
    augmented_matrix = db.Column(db.Text)     # JSON
    rref_matrix = db.Column(db.Text)          # JSON
    rank = db.Column(db.Integer)
    solution_type = db.Column(db.String(20))  # unique | infinite | none
    general_solution = db.Column(db.Text)     # JSON
    null_space_basis = db.Column(db.Text)     # JSON
    created_at = db.Column(db.DateTime, default=_now)
    network = db.relationship("Network", back_populates="solutions")

    def to_dict(self):
        load = lambda s: json.loads(s) if s else None
        return {"id": self.id, "network_id": self.network_id,
                "coefficient_matrix": load(self.coefficient_matrix),
                "augmented_matrix": load(self.augmented_matrix),
                "rref_matrix": load(self.rref_matrix), "rank": self.rank,
                "solution_type": self.solution_type,
                "general_solution": load(self.general_solution),
                "null_space_basis": load(self.null_space_basis),
                "created_at": self.created_at.isoformat() if self.created_at else None}
