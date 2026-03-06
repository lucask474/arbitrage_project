"""
Adaptadores de dados por país (Data Source Layer).

Cada país tem seu adapter específico que busca dados de fontes oficiais confiáveis.
Suporta fallback automático em caso de falha.

Adapters implementados:
- BrazilDataAdapter: Banco Central (API SGS) - Selic + IPCA mensal
- USADataAdapter: Estimativa (FRED com API key)
- FallbackAdapter: Japão, Turquia, México (estimativas)
"""

import os
import time
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional

import requests

from config import BC_SELIC_SERIES, BC_IPCA_MENSAL_SERIES, FRED_API_KEY

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Retry configuration for production resilience
MAX_RETRIES = 3
BASE_BACKOFF = 1  # seconds


@dataclass
class CountryData:
    """Estrutura padronizada de dados por país"""
    id: str
    country: str
    interest_rate: float
    inflation_12m: float
    lat: float
    lon: float
    source: str
    timestamp: str
    confidence: float  # 0-1


class DataSourceAdapter(ABC):
    """Interface base para todos os adapters de dados"""
    
    @abstractmethod
    def fetch(self) -> CountryData:
        """Busca dados da API oficial do país"""
        pass


class BrazilDataAdapter(DataSourceAdapter):
    """
    Adapter para dados do Brasil via API do Banco Central.
    Taxa Selic: API SGS (Sistema Gerenciador de Séries Temporais) - ATUALIZADA DIARIAMENTE
    IPCA: Calculado a partir de IPCA mensal (série 27863) - Menos lag que IPCA 12m
    
    Com retry automático (3 tentativas com backoff exponencial) e offline fallback.
    """
    
    SELIC_SERIES = BC_SELIC_SERIES  # Código da Selic no SGS (diário)
    IPCA_MENSAL_SERIES = BC_IPCA_MENSAL_SERIES  # IPCA mensal em % (divulgado todo mês)
    BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados/ultimos/{}"
    
    def _request_with_retry(self, url: str, timeout: int = 10) -> Optional[Dict]:
        """Faz requisição HTTP com retry exponencial e fallback offline."""
        for attempt in range(MAX_RETRIES):
            try:
                response = requests.get(url, timeout=timeout)
                response.raise_for_status()
                logger.info(f"✓ BC API success on attempt {attempt + 1}")
                return response.json()
            except requests.exceptions.Timeout:
                logger.warning(f"BC API timeout (attempt {attempt + 1}/{MAX_RETRIES})")
            except requests.exceptions.ConnectionError:
                logger.warning(f"BC API connection error (attempt {attempt + 1}/{MAX_RETRIES})")
            except Exception as e:
                logger.warning(f"BC API error: {e} (attempt {attempt + 1}/{MAX_RETRIES})")
            
            if attempt < MAX_RETRIES - 1:
                wait = BASE_BACKOFF * (2 ** attempt)
                logger.info(f"Retry in {wait}s...")
                time.sleep(wait)
        
        logger.error("BC API failed after all retries. Using offline fallback.")
        return None
    
    def fetch(self) -> CountryData:
        try:
            # Busca Selic (taxa anual) - DIÁRIA com retry
            selic_url = f"{self.BASE_URL.format(self.SELIC_SERIES, 1)}?formato=json"
            selic_data = self._request_with_retry(selic_url)
            
            if not selic_data:
                logger.warning("Falling back to offline Brasil data (Selic fetch failed)")
                return self._fetch_fallback()
            
            selic = float(selic_data[0]["valor"])
            selic_data_str = selic_data[0]["data"]  # ex: "18/03/2026"
            
            # Busca IPCA mensal (últimos 15 meses para ter buffer - máximo que a série aceita)
            ipca_url = f"{self.BASE_URL.format(self.IPCA_MENSAL_SERIES, 15)}?formato=json"
            ipca_mensal_data = self._request_with_retry(ipca_url)
            
            if not ipca_mensal_data:
                logger.warning("Falling back to offline Brasil data (IPCA fetch failed)")
                return self._fetch_fallback()
            
            # Calcular IPCA 12 meses a partir dos últimos 12 dados mensais disponíveis
            ipca_12m = self._calculate_ipca_12m(ipca_mensal_data)
            
            # Data mais recente de IPCA mensal
            ipca_date_str = ipca_mensal_data[0]["data"]  # ex: "01/01/2026"
            from datetime import datetime
            ipca_date = datetime.strptime(ipca_date_str, "%d/%m/%Y")
            days_lag = (datetime.now() - ipca_date).days
            
            # Confiança reduz se lag > 45 dias
            confidence = 1.0 if days_lag <= 45 else max(0.8, 1.0 - (days_lag - 45) / 100)
            
            source = f"Banco Central (SGS) - IPCA calculado de {len(ipca_mensal_data)} meses, atualizado há {days_lag} dias"
            
            return CountryData(
                id="BRA",
                country="Brasil",
                interest_rate=selic,
                inflation_12m=round(ipca_12m, 2),
                lat=-14.235,
                lon=-51.925,
                source=source,
                timestamp=datetime.now().isoformat(),
                confidence=confidence
            )
        except Exception as e:
            logger.error(f"Falha ao buscar dados do Brasil: {e}")
            return self._fetch_fallback()
    
    @staticmethod
    def _fetch_fallback() -> CountryData:
        """Fallback offline para Brasil com dados estimados robustos."""
        logger.info("Using Brasil offline fallback (estimated data)")
        return CountryData(
            id="BRA",
            country="Brasil",
            interest_rate=10.5,  # Taxa Selic estimada (março 2026)
            inflation_12m=4.2,  # IPCA 12m estimado
            lat=-14.235,
            lon=-51.925,
            source="Estimativa offline (Banco Central indisponível)",
            timestamp=datetime.now().isoformat(),
            confidence=0.65  # Confiança reduzida em modo offline
        )
    
    @staticmethod
    def _calculate_ipca_12m(ipca_mensal_data: list) -> float:
        """
        Calcula IPCA acumulado 12 meses a partir de dados mensais.
        Usa os últimos 12 registros disponíveis.
        Fórmula: (1 + m1) * (1 + m2) * ... * (1 + m12) - 1
        
        Retorna valor em percentual.
        """
        # Pega os últimos 12 meses disponíveis
        # A lista vem em ordem crescente de data
        if len(ipca_mensal_data) < 12:
            raise ValueError(f"Dados insuficientes: {len(ipca_mensal_data)} meses (mínimo 12)")
        
        # Pega os últimos 12 registros
        dados_12m = ipca_mensal_data[-12:]
        
        # Calcula acumulado
        acumulado = 1.0
        for item in dados_12m:
            taxa_mensal = float(item["valor"]) / 100.0  # Converte % para decimal
            acumulado *= (1.0 + taxa_mensal)
        
        ipca_12m = (acumulado - 1.0) * 100.0  # Converte de volta para %
        return ipca_12m


class FREDDataAdapter(DataSourceAdapter):
    """
    Adapter para dados dos EUA via FRED (Federal Reserve Economic Data).
    Fonte oficial: Federal Reserve Bank of Saint Louis
    
    Series utilizadas:
    - FEDFUNDS: Federal Funds Rate (diário, taxa anual %)
    - CPIAUCSL: Consumer Price Index All Urban (mensal, índice 1982-84=100)
    
    Com retry automático (3 tentativas com backoff exponencial) e offline fallback.
    """
    
    BASE_URL = "https://api.stlouisfed.org/fred/series/observations"
    FEDFUNDS_SERIES = "FEDFUNDS"
    CPI_SERIES = "CPIAUCSL"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    def _request_with_retry(self, url: str, params: Dict, timeout: int = 10) -> Optional[Dict]:
        """Faz requisição HTTP com retry exponencial e fallback offline."""
        for attempt in range(MAX_RETRIES):
            try:
                response = requests.get(url, params=params, timeout=timeout)
                response.raise_for_status()
                logger.info(f"✓ FRED API success on attempt {attempt + 1}")
                return response.json()
            except requests.exceptions.Timeout:
                logger.warning(f"FRED API timeout (attempt {attempt + 1}/{MAX_RETRIES})")
            except requests.exceptions.ConnectionError:
                logger.warning(f"FRED API connection error (attempt {attempt + 1}/{MAX_RETRIES})")
            except Exception as e:
                logger.warning(f"FRED API error: {e} (attempt {attempt + 1}/{MAX_RETRIES})")
            
            if attempt < MAX_RETRIES - 1:
                wait = BASE_BACKOFF * (2 ** attempt)
                logger.info(f"Retry in {wait}s...")
                time.sleep(wait)
        
        logger.error("FRED API failed after all retries. Using offline fallback.")
        return None
    
    def fetch(self) -> CountryData:
        try:
            if not self.api_key:
                logger.warning("FRED_API_KEY não configurada. Usando offline fallback.")
                return self._fetch_fallback()
            
            # Busca Fed Funds Rate (última observação)
            fed_funds = self._fetch_series_latest(self.FEDFUNDS_SERIES)
            if fed_funds is None:
                return self._fetch_fallback()
            
            # Busca CPI e calcula inflação 12m
            cpi_12m = self._fetch_cpi_12m_inflation()
            if cpi_12m is None:
                return self._fetch_fallback()
            
            return CountryData(
                id="USA",
                country="Estados Unidos",
                interest_rate=fed_funds,
                inflation_12m=cpi_12m,
                lat=37.0902,
                lon=-95.7129,
                source="FRED (Federal Reserve Economic Data) - Oficial",
                timestamp=datetime.now().isoformat(),
                confidence=0.98  # Confiança muito alta (dados oficiais Fed)
            )
        except Exception as e:
            logger.error(f"Falha ao buscar dados dos EUA via FRED: {e}")
            return self._fetch_fallback()
    
    def _fetch_series_latest(self, series_id: str) -> Optional[float]:
        """Fetch a single series' latest value with retry"""
        url = self.BASE_URL
        params = {
            "series_id": series_id,
            "api_key": self.api_key,
            "limit": 12,
            "sort_order": "desc",
            "file_type": "json"
        }
        
        data = self._request_with_retry(url, params)
        if not data:
            return None
        
        if "observations" not in data or not data["observations"]:
            logger.error(f"Nenhuma observação encontrada para {series_id}")
            return None
        
        for obs in data["observations"]:
            valor = obs.get("value")
            if valor not in (".", None):
                return float(valor)

        logger.error(f"Nenhum valor numérico válido para {series_id}")
        return None
    
    def _fetch_cpi_12m_inflation(self) -> Optional[float]:
        """
        Calcula inflação 12 meses usando CPI (Consumer Price Index).
        Fórmula: ((CPI_atual / CPI_12m_atrás) - 1) * 100
        """
        result = self._fetch_index_12m_change(self.CPI_SERIES)
        return result

    def _fetch_index_12m_change(self, series_id: str) -> Optional[float]:
        """
        Calcula variação de 12 meses de uma série de índice com retry.
        Fórmula: ((Índice_atual / Índice_12m_atrás) - 1) * 100
        """
        url = self.BASE_URL
        params = {
            "series_id": series_id,
            "api_key": self.api_key,
            "limit": 24,  # buffer para lidar com valores faltantes
            "sort_order": "desc",
            "file_type": "json"
        }
        
        data = self._request_with_retry(url, params)
        if not data:
            return None
        
        if "observations" not in data or len(data["observations"]) < 2:
            logger.error(f"Dados insuficientes para calcular 12m na série {series_id}")
            return None

        obs_validas = [o for o in data["observations"] if o.get("value") not in (".", None)]
        if len(obs_validas) < 13:
            logger.error(f"Dados válidos insuficientes para calcular 12m na série {series_id}")
            return None

        obs = sorted(obs_validas, key=lambda x: x["date"])
        
        try:
            # Pega o CPI atual (último) e o de 12 meses atrás
            cpi_atual = float(obs[-1]["value"])
            cpi_12m_atras = float(obs[-13]["value"])
            
            inflacao_12m = ((cpi_atual / cpi_12m_atras) - 1.0) * 100.0
            return round(inflacao_12m, 2)
        except Exception as e:
            logger.error(f"Erro ao calcular 12m para {series_id}: {e}")
            return None
    
    @staticmethod
    def _fetch_fallback() -> CountryData:
        """Fallback offline para EUA com dados estimados robustos."""
        logger.info("Using USA offline fallback (estimated data)")
        return CountryData(
            id="USA",
            country="Estados Unidos",
            interest_rate=4.5,  # Fed Funds Rate estimado (março 2026)
            inflation_12m=3.2,  # CPI anual estimado
            lat=37.0902,
            lon=-95.7129,
            source="Estimativa offline (FRED indisponível)",
            timestamp=datetime.now().isoformat(),
            confidence=0.65  # Confiança reduzida em modo offline
        )


class USADataAdapter(DataSourceAdapter):
    """
    Adapter para dados dos EUA.
    Tenta FRED (Federal Reserve Economic Data) primeiro.
    Se FRED falhar, usa estimativa como fallback.
    """
    
    def __init__(self, fred_api_key: str = None):
        self.fred_api_key = fred_api_key
    
    def fetch(self) -> CountryData:
        # Tenta FRED primeiro
        if self.fred_api_key:
            try:
                fred_adapter = FREDDataAdapter(self.fred_api_key)
                return fred_adapter.fetch()
            except Exception as e:
                print(f"  ⚠️ FRED falhou ({str(e)[:50]}...), usando estimativa")
        
        # Fallback para estimativa
        return self._fetch_fallback()
    
    def _fetch_fallback(self) -> CountryData:
        """Fallback para estimativa quando FRED não está disponível"""
        try:
            # Valores aproximados baseados em fontes públicas (março 2026)
            fed_rate = 4.5  # Fed Funds Rate
            inflation_12m = 3.2  # CPI anual
            
            return CountryData(
                id="USA",
                country="Estados Unidos",
                interest_rate=fed_rate,
                inflation_12m=inflation_12m,
                lat=37.0902,
                lon=-95.7129,
                source="Estimativa (FRED indisponível - configure FRED_API_KEY)",
                timestamp=datetime.now().isoformat(),
                confidence=0.7  # Confiança média (dados estimados)
            )
        except Exception as e:
            raise RuntimeError(f"Falha ao buscar dados dos EUA: {e}")


class JapanDataAdapter(DataSourceAdapter):
    """
    Adapter para dados do Japão.
    Tenta FRED (séries OECD no FRED) primeiro.
    Se falhar, usa fallback estimado.
    """

    JPN_INTEREST_SERIES = "IRSTCI01JPM156N"  # Short-Term Interest Rate: Japan
    JPN_CPI_INDEX_SERIES = "JPNCPIALLMINMEI"  # CPI Total Index: Japan

    def __init__(self, fred_api_key: str = None):
        self.fred_api_key = fred_api_key

    def fetch(self) -> CountryData:
        if self.fred_api_key:
            try:
                fred = FREDDataAdapter(self.fred_api_key)
                interest_rate = fred._fetch_series_latest(self.JPN_INTEREST_SERIES)
                inflation_12m = fred._fetch_index_12m_change(self.JPN_CPI_INDEX_SERIES)

                return CountryData(
                    id="JPN",
                    country="Japão",
                    interest_rate=round(interest_rate, 2),
                    inflation_12m=round(inflation_12m, 2),
                    lat=36.2048,
                    lon=138.2529,
                    source="FRED/OECD (Japão) - Taxa curta + CPI 12m",
                    timestamp=datetime.now().isoformat(),
                    confidence=0.92
                )
            except Exception as e:
                print(f"  ⚠️ FRED Japão falhou ({str(e)[:50]}...), usando fallback")

        return FallbackAdapter("JPN").fetch()


class TurkeyDataAdapter(DataSourceAdapter):
    """
    Adapter para dados da Turquia.
    Tenta FRED (séries OECD no FRED) primeiro.
    Se falhar, usa fallback estimado.
    """

    TUR_INTEREST_SERIES = "IRSTCI01TRM156N"  # Short-Term Interest Rate: Turkiye
    TUR_CPI_INDEX_SERIES = "TURCPIALLMINMEI"  # CPI Total Index: Turkiye

    def __init__(self, fred_api_key: str = None):
        self.fred_api_key = fred_api_key

    def fetch(self) -> CountryData:
        if self.fred_api_key:
            try:
                fred = FREDDataAdapter(self.fred_api_key)
                interest_rate = fred._fetch_series_latest(self.TUR_INTEREST_SERIES)
                inflation_12m = fred._fetch_index_12m_change(self.TUR_CPI_INDEX_SERIES)

                return CountryData(
                    id="TUR",
                    country="Turquia",
                    interest_rate=round(interest_rate, 2),
                    inflation_12m=round(inflation_12m, 2),
                    lat=38.9637,
                    lon=35.2433,
                    source="FRED/OECD (Turquia) - Taxa curta + CPI 12m",
                    timestamp=datetime.now().isoformat(),
                    confidence=0.9
                )
            except Exception as e:
                print(f"  ⚠️ FRED Turquia falhou ({str(e)[:50]}...), usando fallback")

        return FallbackAdapter("TUR").fetch()


class MexicoDataAdapter(DataSourceAdapter):
    """
    Adapter para dados do México.
    Tenta FRED (séries OECD no FRED) primeiro.
    Se falhar, usa fallback estimado.
    """

    MEX_INTEREST_SERIES = "IRSTCI01MXM156N"  # Short-Term Interest Rate: Mexico
    MEX_CPI_INDEX_SERIES = "MEXCPIALLMINMEI"  # CPI Total Index: Mexico

    def __init__(self, fred_api_key: str = None):
        self.fred_api_key = fred_api_key

    def fetch(self) -> CountryData:
        if self.fred_api_key:
            try:
                fred = FREDDataAdapter(self.fred_api_key)
                interest_rate = fred._fetch_series_latest(self.MEX_INTEREST_SERIES)
                inflation_12m = fred._fetch_index_12m_change(self.MEX_CPI_INDEX_SERIES)

                return CountryData(
                    id="MEX",
                    country="México",
                    interest_rate=round(interest_rate, 2),
                    inflation_12m=round(inflation_12m, 2),
                    lat=23.6345,
                    lon=-102.5528,
                    source="FRED/OECD (México) - Taxa curta + CPI 12m",
                    timestamp=datetime.now().isoformat(),
                    confidence=0.9
                )
            except Exception as e:
                print(f"  ⚠️ FRED México falhou ({str(e)[:50]}...), usando fallback")

        return FallbackAdapter("MEX").fetch()


class FallbackAdapter(DataSourceAdapter):
    """
    Adapter de fallback usando estimativas para países sem API direta.
    Em produção, implementar APIs específicas (BOJ, CBRT, Banxico).
    """
    
    FALLBACK_DATA = {
        "JPN": {
            "country": "Japão",
            "interest_rate": -0.1,  # BOJ mantém taxa negativa
            "inflation_12m": 2.5,
            "lat": 36.2048,
            "lon": 138.2529
        },
        "TUR": {
            "country": "Turquia",
            "interest_rate": 50.0,  # CBRT (alta volatilidade)
            "inflation_12m": 67.0,
            "lat": 38.9637,
            "lon": 35.2433
        },
        "MEX": {
            "country": "México",
            "interest_rate": 11.0,  # Banxico
            "inflation_12m": 4.5,
            "lat": 23.6345,
            "lon": -102.5528
        }
    }
    
    def __init__(self, country_id: str):
        self.country_id = country_id
    
    def fetch(self) -> CountryData:
        if self.country_id not in self.FALLBACK_DATA:
            raise ValueError(f"País {self.country_id} não suportado no fallback")
        
        data = self.FALLBACK_DATA[self.country_id]
        return CountryData(
            id=self.country_id,
            country=data["country"],
            interest_rate=data["interest_rate"],
            inflation_12m=data["inflation_12m"],
            lat=data["lat"],
            lon=data["lon"],
            source="Fallback (estimativa - ATUALIZAR COM API REAL)",
            timestamp=datetime.now().isoformat(),
            confidence=0.6  # Baixa confiança (dados estimados)
        )


class DataSourceAgent:
    """
    Agente que orquestra a coleta de dados de múltiplas fontes.
    Tenta APIs primárias e usa fallback em caso de falha.
    """
    
    def __init__(self):
        self.adapters = {
            "BRA": BrazilDataAdapter(),
            "USA": USADataAdapter(fred_api_key=FRED_API_KEY),
            "JPN": JapanDataAdapter(fred_api_key=FRED_API_KEY),
            "TUR": TurkeyDataAdapter(fred_api_key=FRED_API_KEY),
            "MEX": MexicoDataAdapter(fred_api_key=FRED_API_KEY)
        }
    
    def collect_all(self) -> Dict[str, CountryData]:
        """
        Coleta dados de todos os países.
        Continua mesmo se um país falhar.
        """
        results = {}
        errors = []
        
        for country_id, adapter in self.adapters.items():
            try:
                print(f"Coletando dados: {country_id}...", end=" ")
                data = adapter.fetch()
                results[country_id] = data
                print(f"✓ ({data.source})")
            except Exception as e:
                print(f"✗ FALHA: {e}")
                errors.append(f"{country_id}: {e}")
        
        if not results:
            raise RuntimeError(f"Nenhum dado coletado. Erros: {errors}")
        
        return results
