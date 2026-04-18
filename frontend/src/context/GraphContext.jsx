import { createContext, useContext, useReducer } from 'react';

const GraphContext = createContext();

const initialState = {
    expCodeFilter: [],
    dataFilters: {}
};

const graphReducer = (state, action) => {
    switch (action.type) {
        case 'ADD_EXP_CODE_FILTERS':
            return {
                ...state,
                expCodeFilter: action.payload
            };
        case 'ADD_FILTERS':
            return {
                ...state,
                dataFilters: action.payload
            };

        default:
            return state;
    }
};

export const GraphProvider = ({ children }) => {
    const [state, dispatch] = useReducer(graphReducer, initialState);

    return <GraphContext.Provider value={{ state, dispatch }}>{children}</GraphContext.Provider>;
};

export const useGraphFilter = () => useContext(GraphContext);
