// Frontend Urls

export const PRINT_PAGE_URL = (title) => `/frontend/print-page?title=${encodeURIComponent(title)}`;
export const GET_BACKTRACE_LINK = (modelName, id) =>
    `/frontend/rca/backtrace/?model_name=${modelName}&id=${id}`;

export const GET_GRAIN_ANALYSIS_TABLE_URL = (analysis_id) =>
    `/frontend/anode-grain-analysis-table?anode_analysis_id=${analysis_id}`;
export const GET_GRAPH_REPO_PAGE_URL = (id, showSlowLoadGraphs) =>
    `/frontend/graph-repo/${id ? `?id=${id}&showSlowLoadGraphs=${!!showSlowLoadGraphs}` : ''}`;

export const GET_DATA_TABLE_PAGE_URL = (modelName, sort_by = '', modelId = '', action = '') =>
    `/frontend/data_table/${modelName}/?sort=${sort_by}&modelId=${modelId}&action=${action}`;

export const HOME_PAGE_URL = '/frontend/';

// API Urls

export const GET_ANODES = (search = '') => `/chakr_app/anode/get_anodes?search=${search}`;
export const GET_PREVIOUS_GRAIN_ANALYSIS = (anodeId, title) =>
    `/chakr_app/api/v0/anode_grain_analysis/get-anode-prev-analysis/${anodeId}?title=${encodeURIComponent(
        title
    )}`;
export const ANALYSE_ANODE_GRAIN_URL = '/chakr_app/api/v0/anode_grain_analysis/analyse-grain-image';
export const GET_ANALYSIS_OPTIONS = (anodeId) =>
    `/chakr_app/api/v0/anode_grain_analysis/get-anode-analysis-options/${anodeId}/`;
export const GET_GRAIN_ANALYSIS_TABLE = (analysis_id) =>
    `/chakr_app/api/v0/anode_grain_analysis/get-analysis-grain-table?anode_analysis_id=${analysis_id}`;
export const APPROVE_ANODE_ANALYSIS_URL = (analysisId) =>
    `/chakr_app/api/v0/anode_grain_analysis/approve-anode-analysis/${analysisId}/`;

export const UPLOAD_RAW_DATA_URL = '/chakr_app/upload_raw_data_file1/';
export const GET_MARK_UPLOAD_COMPLETE_URL = (expCode) =>
    `/chakr_app/api/v0/raw_file_upload/complete_raw_file_upload_process/?id=${expCode}`;
export const GET_DELETE_RAW_FILES_URL = (expCode) =>
    `/chakr_app/api/v0/raw_file_upload/delete_all_raw_files/?id=${expCode}`;
export const GET_GRAPH_REPO_TABLE_DATA = (testId) => `/chakr_graph/table-data/?test_id=${testId}`;
export const GET_GRAPH_REPO_CELL_TEST_URL = (uniqueId, showSlowLoadGraphs) =>
    `/chakr_app/api/v0/graph-repo/celltest/get-celltest-graph/?id=${uniqueId}&graphCollection=${
        showSlowLoadGraphs ? 'slow' : 'fast'
    }Load`;
export const GET_PCVT_DATA_URL = ({ uniqueId, startTime, endTime, functionToDownSample }) =>
    `/chakr_app/api/v0/graph-repo/celltest/get-pcvt-graph/?id=${uniqueId}&startTime=${startTime}&endTime=${endTime}&functionToDownSample=${functionToDownSample}`;
export const REFRESH_GRAPH_REPO_FILE_CACHE_URL =
    '/chakr_app/api/v0/graph-repo/fetch-graph-repo-file-names-from-s3/';

export const SAVE_SHORT_FORM_RE_DYNAMIC_DATA_URL =
    '/chakr_app/api/v0/mini-forms/save-re-dynamic-data';
export const UPDATE_VISIT_COUNT = (url) => `/internal_services/update_visit_count?url=${url}`;
export const GET_VISIT_ANALYTICS = '/internal_services/get_visit_analytics';

export const FEEDBACK_FORM_URL =
    'https://forms.office.com/pages/responsepage.aspx?id=XGrnwQ-hOkGIeudrgiGKW4jLH0qrwh1HkcVn5ewwmVpUQ1I1UFc4TTZGQTMxOFNEM1FYWVZTMElTRS4u';

export const GET_NOTIFICATION_URL = (concernedModel, id) => {
    const NOTIFICATION_URLS = {
        Task: (id) => `/frontend/task/admin?taskId=${id}`,
        DOE: (id) => `/frontend/doe-dashboard?infoDoeId=${id}`
    };
    return NOTIFICATION_URLS[concernedModel]?.(id) || '#';
};
