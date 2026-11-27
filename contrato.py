"""
contrato.py — Esquemas Pydantic / TypedDict y Contratos de Datos del Proyecto Final Trenes.

Garantiza que todos los módulos compartan exactamente las mismas estructuras
sin incompatibilidades de nombres (pagina vs page, documento_id vs doc_id).
"""

from typing import TypedDict, Literal, List, Optional
from pydantic import BaseModel, Field

# Estados válidos del veredicto probatorio
EstadoVeredicto = Literal["respaldada", "sin_respaldo", "contradicha"]
NivelConfianza = Literal["alta", "baja"]


class Documento(TypedDict):
    id: str           # "DEM", "CON", "DOC-1"
    titulo: str       # "Demanda", "Contestación", "Orden de Compra"
    tipo: str         # "demanda", "contestacion", "prueba"
    path: str
    paginas: int


class Origen(TypedDict):
    documento_id: str  # "DEM"
    pagina: int


class Item(TypedDict):
    id: str           # "AF-01"
    texto: str        # Texto de la afirmación
    origen: Origen


class Evidencia(TypedDict):
    documento_id: str  # "DOC-1"
    pagina: int
    fragmento: str     # Cita textual exacta


class Veredicto(TypedDict):
    item_id: str
    estado: EstadoVeredicto
    evidencia: List[Evidencia]
    confianza: NivelConfianza
    nota: str


# Clases Pydantic para Structured Output estricto (strict=True)
class EvidenciaPydantic(BaseModel):
    documento_id: str = Field(
        description="ID del documento del expediente que sirve de prueba, ej: DOC-1"
    )
    pagina: int = Field(
        description="Número de página exacta del PDF donde figura la evidencia (1-indexed)"
    )
    fragmento: str = Field(
        description="Cita textual exacta que respalda o contradice el hecho"
    )


class VeredictoPydantic(BaseModel):
    item_id: str = Field(
        description="ID de la afirmación verificada, ej: AF-01"
    )
    estado: EstadoVeredicto = Field(
        description="Estado del veredicto: respaldada | sin_respaldo | contradicha"
    )
    evidencia: List[EvidenciaPydantic] = Field(
        default_factory=list,
        description="Lista de citas documentales (vacía si el estado es sin_respaldo)"
    )
    confianza: NivelConfianza = Field(
        description="alta si la prueba es concluyente, baja si requiere revisión humana (ej. negada en contestación CON o ambigua)"
    )
    nota: str = Field(
        description="Síntesis fundamentada de la verificación"
    )

