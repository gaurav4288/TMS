import React, { createContext, useReducer } from 'react';

export const SlotsheetContext = createContext();

const slotsheetReducer = (state, action) => {
    switch (action.type) {
        case 'CHANGE_CREATE_SHOW':
            return {
                ...state,
                showCreate: action.payload
            };
        case 'CHANGE_EC_CREATE_SHOW':
            return {
                ...state,
                showEcCreate: action.payload
            };
        case 'CHANGE_MATERIAL_CREATE_SHOW':
            return {
                ...state,
                showMaterialCreate: action.payload
            };

        default:
            return state;
    }
};

export const SlotsheetProvider = ({ children }) => {
    const [state, dispatch] = useReducer(slotsheetReducer, {
        showCreate: false,
        showEcCreate: false,
        showMaterialCreate: false,
    });

    return (
        <SlotsheetContext.Provider value={{ state, dispatch }}>
            {children}
        </SlotsheetContext.Provider>
    );
};
