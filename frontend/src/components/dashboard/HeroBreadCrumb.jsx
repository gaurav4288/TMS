import { Link } from 'react-router-dom';
import React from 'react';

import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator
} from '@/components/ui/breadcrumb';

export function HeroBreadCrumb({ option }) {
  return (
    <div className="mb-4">
      <Breadcrumb>
        <BreadcrumbList className="flex items-center gap-2">
          {option.map((item, index) => (
            <React.Fragment key={index}>
              <BreadcrumbItem>
                {/* 🔹 ROUTE LINKS */}
                {item.route ? (
                  <BreadcrumbLink asChild>
                    <Link
                      to={item.route}
                      className="
                        text-zinc-600 font-medium 
                        hover:text-indigo-600 hover:underline
                        transition-all
                      ">
                      {item.text}
                    </Link>
                  </BreadcrumbLink>
                ) : item.active ? (
                  /* 🔥 ACTIVE STEP STYLE */
                  <BreadcrumbPage
                    className="
                      font-extrabold text-indigo-600
                      text-sm tracking-wide
                      bg-indigo-50 px-2.5 py-1 rounded-md
                      shadow-sm border border-indigo-200
                    ">
                    {item.text}
                  </BreadcrumbPage>
                ) : (
                  /* 🔹 Normal text for non-clickable items */
                  <span className="text-zinc-500 font-medium">{item.text}</span>
                )}
              </BreadcrumbItem>

              {/* Separator */}
              {index < option.length - 1 && <BreadcrumbSeparator className="text-zinc-400" />}
            </React.Fragment>
          ))}
        </BreadcrumbList>
      </Breadcrumb>
    </div>
  );
}
