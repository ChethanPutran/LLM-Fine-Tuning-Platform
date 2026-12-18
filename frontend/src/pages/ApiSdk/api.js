// API & SDK screen call (d21 "ApiSdk", api/planned/admin.py).
import { apiService } from '../../services/api';

export const getSdkInfo = () => apiService.request('/sdk');
