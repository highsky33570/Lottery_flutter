import 'api_client.dart';

/// Thin REST wrapper matching docs/API_CONTRACT.md.
class LotteryApi {
  LotteryApi(this._client);

  final ApiClient _client;

  Future<Map<String, dynamic>> catalog() => _client.getJson('/api/catalog');

  Future<Map<String, dynamic>> latest() => _client.getJson('/api/draws/latest');

  Future<Map<String, dynamic>> history(String code, {int limit = 60}) =>
      _client.getJson('/api/draws/$code/history', query: {'limit': limit});

  Future<Map<String, dynamic>> homeExtras() => _client.getJson('/api/home/extras');

  Future<Map<String, dynamic>> health() => _client.getJson('/api/health');
}
